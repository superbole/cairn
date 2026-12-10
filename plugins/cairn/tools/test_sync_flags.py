"""Flag safety for the tools that shell out to an issue host CLI (issue #18, v1.22.0).

    python plugins/cairn/tools/test_sync_flags.py

WHY THIS IS A TEST AND NOT A CODE REVIEW. All three scripts read `sys.argv` by hand, so an
unrecognised flag fell straight through to the DEFAULT path — and for `sync_backlog.py` the
default path is the real sync. Two agents ran `--help` on 2026-08-30 expecting usage text and
pushed issue bodies to GitHub instead: an outward-facing write nobody chose, the second one
after the first was already logged in `~/.claude/MISTAKES.md`.

The regression is invisible from the outside — a silent fallthrough looks exactly like a tool
that ran correctly — so it needs a test that asserts on the CLI calls THEMSELVES.

THE SEAM MOVED IN v1.34.0 (issue #11). `sync_backlog._gh` is gone; every provider call now
goes through `issue_host.IssueHost._run`, so that ONE method is what gets replaced with a
recorder here. Backend-specific argv and detection are covered separately, in
`test_issue_host.py`. Nothing in either file touches the network, a host, or any file in the
repo.
"""
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1
            else Path(__file__).resolve().parent.parent).resolve()
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "tools"))

import backlog_file                                    # noqa: E402
import issue_host                                      # noqa: E402
import sync_backlog as sb                              # noqa: E402
import label_backlog as lb                             # noqa: E402

# The shell's repo is pinned to "none" for every section: a sync whose resolved root is not the
# shell's repo now REFUSES (v1.69.0), and these sections stub the root to a fixture while the
# test runs from wherever it was started. The refusal has its own section, which sets this.
sb._cwd_toplevel = lambda cwd=None: None

fails = []


def check(label, got, want):
    ok = got == want
    if not ok:
        fails.append(label)
    print(f"   {'ok  ' if ok else 'FAIL'} {label}" + ("" if ok else f"  got={got!r} want={want!r}"))


def _raises(fn):
    """The exception class name a call raises, or None."""
    try:
        fn()
    except Exception as exc:
        return type(exc).__name__
    return None


def exits(label, fn, code):
    try:
        fn()
    except SystemExit as e:
        check(label, e.code, code)
        return
    check(label, "no SystemExit", code)


# `gh` verbs that CHANGE something on GitHub. Everything else is a read.
WRITES = {("issue", "create"), ("issue", "close"), ("issue", "edit"),
          ("label", "create"), ("label", "edit"), ("label", "delete")}


def items():
    """Four items covering every branch push() has: close, file, re-body, label-only."""
    return [
        {"n": 1, "title": "Already done", "model": "Sonnet 5", "effort": "medium",
         "attend": "AFK", "mode": "Auto", "added": "2026-08-01", "issue": 11,
         "queued": False, "inbound": False, "closed": "2026-08-30", "text": "t", "body": []},
        {"n": 2, "title": "Never synced", "model": "Opus 5", "effort": "high",
         "attend": "HITL", "mode": "Plan", "added": "2026-08-02", "issue": None,
         "queued": False, "inbound": False, "closed": None, "text": "t", "body": []},
        {"n": 3, "title": "Body has drifted", "model": None, "effort": None,
         "attend": "AFK", "mode": None, "added": "2026-08-03", "issue": 13,
         "queued": False, "inbound": False, "closed": None, "text": "new text", "body": []},
        {"n": 4, "title": "In step", "model": None, "effort": None,
         "attend": "AFK", "mode": None, "added": "2026-08-04", "issue": 14,
         "queued": False, "inbound": False, "closed": None, "text": "same", "body": []},
    ]


def remote_raw():
    """What `gh issue list --json` would return: #13 stale, #14 current, #15 unseen."""
    in_step = [i for i in items() if i["n"] == 4][0]
    return [
        {"number": 13, "title": "Body has drifted", "body": "the OLD body",
         "author": {"login": "example-user"}, "labels": [{"name": "backlog"}]},
        {"number": 14, "title": "In step", "body": sb._body(in_step),
         "author": {"login": "example-user"}, "labels": [{"name": "backlog"}, {"name": "afk"}]},
        {"number": 15, "title": "Filed by someone else", "body": "please fix",
         "author": {"login": "a-stranger"}, "labels": []},
    ]


def remote_norm():
    """The same three, in `issue_host`'s normalised shape — what the sync now sees."""
    return issue_host.GitHubHost.normalise(remote_raw())


def fake_run(calls, cli="gh"):
    """A stand-in for `IssueHost._run` — the ONE subprocess seam in the whole layer."""
    def _run(self, *args, **_):
        calls.append(tuple(args))
        if args[:2] == ("repo", "view"):
            return json.dumps({"nameWithOwner": "example-user/agent-reentry",
                               "hasIssuesEnabled": True,
                               "owner": {"login": "example-user"}}), ""
        if args[:2] == ("issue", "list"):
            return json.dumps(remote_raw()), ""
        if args[:2] == ("issue", "create"):
            return "https://github.com/example-user/agent-reentry/issues/42\n", ""
        return "", ""
    return _run


def run(argv):
    """Run main() with every outward call recorded and every file write intercepted."""
    calls, written = [], []

    saved = (issue_host.IssueHost._run, issue_host.detect,
             backlog_file.exists, backlog_file.parse, backlog_file.unparsed_headings,
             backlog_file.write, backlog_file.counts, backlog_file.next_id,
             backlog_file.changelog_covers)
    issue_host.IssueHost._run = fake_run(calls)
    # The v1.34.0 pre-flight guard reads the REAL BACKLOG.md off disk; with `parse` stubbed
    # to four fictional items it would call every real heading stranded and refuse. Its own
    # behaviour is asserted in section 7, against a fixture.
    backlog_file.unparsed_headings = lambda root: []
    # Detection itself shells out to `git`; pin it so the test does not depend on which
    # checkout it happens to be run from.
    issue_host.detect = lambda root, override="": (
        issue_host.GitHubHost(Path("."), "github.com"), "")
    backlog_file.exists = lambda root: True
    backlog_file.parse = lambda root: items()
    backlog_file.write = lambda root, its, name: written.append([dict(i) for i in its])
    backlog_file.counts = lambda root: (4, 3, 0)
    backlog_file.next_id = lambda root: 9
    # B45's CHANGELOG.md coverage gate is its own concern (see the dedicated section below);
    # every OTHER assertion here predates it and assumes a closed item just closes and drops,
    # so pin it "covered" everywhere except where a section overrides it.
    backlog_file.changelog_covers = lambda root, it: True
    try:
        rc = sb.main(argv)
    finally:
        (issue_host.IssueHost._run, issue_host.detect,
         backlog_file.exists, backlog_file.parse, backlog_file.unparsed_headings,
         backlog_file.write, backlog_file.counts, backlog_file.next_id,
         backlog_file.changelog_covers) = saved
    return rc, calls, written


def writes(calls):
    return [c for c in calls if c[:2] in WRITES]


print("1. --help and an unknown flag stop in the parser, before any work")
exits("sync --help exits 0", lambda: sb._parse_args(["--help"]), 0)
exits("sync -h exits 0", lambda: sb._parse_args(["-h"]), 0)
exits("sync --bogus exits 2", lambda: sb._parse_args(["--bogus-flag"]), 2)
exits("sync bare word exits 2", lambda: sb._parse_args(["sync"]), 2)
exits("label --help exits 0", lambda: lb._parse_args(["--help"]), 0)
exits("label --bogus exits 2", lambda: lb._parse_args(["--bogus-flag"]), 2)

print("\n2. --dry-run makes READS only, and writes no file")
rc, calls, written = run(["--dry-run"])
check("exit 0", rc, 0)
check("no mutating host call", writes(calls), [])
check("the host was still read (open listing, plus B37's any-state listing)",
      [c[:2] for c in calls],
      [("repo", "view"), ("issue", "list"), ("issue", "list")])
check("BACKLOG.md not rewritten", written, [])

print("\n3. the default run still does the real sync — flags changed, behaviour did not")
rc, calls, written = run([])
check("exit 0", rc, 0)
check("closed #11", ("issue", "close", "11") in [c[:3] for c in calls], True)
check("filed the unsynced item", ("issue", "create") in [c[:2] for c in calls], True)
check("re-bodied the drifted #13", ("issue", "edit", "13") in [c[:3] for c in calls], True)
check("BACKLOG.md rewritten once", len(written), 1)
check("the closed item was dropped", [i["n"] for i in written[0]], [2, 3, 4, 9])
check("#15 pulled in as B9", written[0][-1]["issue"], 15)
check("and marked inbound", written[0][-1]["inbound"], True)

print("\n4. --push and --pull still mean one half each")
rc, calls, written = run(["--push"])
check("--push files and closes", len(writes(calls)) > 0, True)
check("--push pulls nothing", [i["n"] for i in written[0]], [2, 3, 4])
rc, calls, written = run(["--pull"])
check("--pull mutates nothing", writes(calls), [])
check("--pull still appends B9", [i["n"] for i in written[0]], [1, 2, 3, 4, 9])

print("\n5. --dry-run reports every change it declined to make")
log = []  # main() prints; re-derive the same lines through push/pull directly
its = items()
calls5 = []
issue_host.IssueHost._run, saved5 = fake_run(calls5), issue_host.IssueHost._run
saved5cc, backlog_file.changelog_covers = backlog_file.changelog_covers, (lambda root, it: True)
try:
    host = issue_host.GitHubHost(Path("."), "github.com")
    log += sb.push(host, its, Path("."), "r", {i["number"]: i for i in remote_norm()}, set(), True)
finally:
    issue_host.IssueHost._run = saved5
    backlog_file.changelog_covers = saved5cc
check("said it would close", any("would close #11" in ln for ln in log), True)
check("said it would file", any("would file" in ln for ln in log), True)
check("said it would re-body", any("would update #13" in ln for ln in log), True)
check("said nothing about #14", any("#14" in ln for ln in log), False)
check("a dry push made no write call", writes(calls5), [])

print("\n6. label_backlog --ensure --dry-run creates nothing")
calls = []


def fake_lb_run(self, *args, **_):
    calls.append(tuple(args))
    if args[:2] == ("label", "list"):
        return json.dumps([{"name": "backlog"}]), ""
    if args[:2] == ("issue", "list"):
        return json.dumps([]), ""
    return "", ""


saved_run = issue_host.IssueHost._run
issue_host.IssueHost._run = fake_lb_run
try:
    line = lb.ensure(issue_host.GitHubHost(Path("."), "github.com"), "", dry=True)
finally:
    issue_host.IssueHost._run = saved_run
check("no label created", writes(calls), [])
check("named the missing three", "would create displaced, afk, hitl" in line, True)

print("\n7. a BACKLOG.md this parser cannot fully read is REFUSED, before any host call")
# The hazard, exactly as found in ~/Projects/workspace on 2026-09-03: headings written
# `## 12.` instead of `## B12.`, so `parse()` saw nothing and a regenerate would have deleted
# 206 lines. B46 (2026-09-05) fixed the `## 12.` half — a bare integer heading now parses as
# an alias for `## Bn.` — so what is left to refuse a sync over is `## 2b.`: no integer for
# `n` to become. One stranded heading is still enough to refuse the whole sync.
import tempfile                                        # noqa: E402

fix = Path(tempfile.mkdtemp())
(fix / "BACKLOG.md").write_text(
    "# BACKLOG — workspace\n\n"
    "## 12. Turn the webroot into a real checkout\n"
    "`Sonnet 5` · effort `medium` · `HITL/Auto` · added 2026-09-03\n\nbody\n\n"
    "## 2b. Extend agent-reentry to STAGING\n"
    "added 2026-09-02\n\nbody\n\n"
    "## B7. This one is in the right shape\n"
    "added 2026-09-01 · issue `#7`\n\nbody\n", encoding="utf-8")

stranded = backlog_file.unparsed_headings(fix)
check("only the letter-suffix heading is named now (B46 fixed the bare-integer half)",
      len(stranded), 1)
check("the well-formed one is not", any("B7" in s for s in stranded), False)
check("B46: parse() now sees the bare-integer heading too, alongside the well-formed one",
      [i["n"] for i in backlog_file.parse(fix)], [12, 7])   # file order: 12 appears before B7

calls7 = []
saved7 = (issue_host.IssueHost._run, issue_host.detect, sb.project_root)
issue_host.IssueHost._run = fake_run(calls7)
issue_host.detect = lambda root, override="": (
    issue_host.GitHubHost(Path("."), "github.com"), "")
sb.project_root = lambda: fix
try:
    rc = sb.main([])
finally:
    (issue_host.IssueHost._run, issue_host.detect, sb.project_root) = saved7
check("the sync exits 0 (a wrap must never fail over the backlog)", rc, 0)
check("and made NO host call at all — not even a read", calls7, [])
check("the file is untouched — the still-stranded '2b' heading is exactly as written",
      "## 2b." in (fix / "BACKLOG.md").read_text(encoding="utf-8"), True)

check("write() refuses too, so a wrap cannot clobber it either",
      _raises(lambda: backlog_file.write(fix, [], "workspace")), "Unreadable")
check("…and force=True is the documented escape hatch",
      _raises(lambda: backlog_file.write(fix, backlog_file.parse(fix), "workspace",
                                         force=True)), None)

print("\n7b. B67 - two items sharing an id are REFUSED, before any host call")
# The 2026-10-02 collision: an agent read the floor marker as "next free" and wrote a second
# `## B103.`; both the dry run and the real run then filed an issue for it.
import io                                              # noqa: E402
import contextlib                                      # noqa: E402

fix7b = Path(tempfile.mkdtemp())
dup7b = ("# BACKLOG — fixture\n<!-- next-id: 103 -->\n\n"
         "## B103. The one already filed\n"
         "`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-30` · issue `#114`\n\nbody\n\n"
         "## B103. The new one that reused the id\n"
         "`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-10-02`\n\nbody\n")
(fix7b / "BACKLOG.md").write_text(dup7b, encoding="utf-8")
for argv7b in ([], ["--dry-run"]):
    calls7b = []
    saved7b = (issue_host.IssueHost._run, issue_host.detect, sb.project_root)
    issue_host.IssueHost._run = fake_run(calls7b)
    issue_host.detect = lambda root, override="": (
        issue_host.GitHubHost(Path("."), "github.com"), "")
    sb.project_root = lambda: fix7b
    out7b = io.StringIO()
    try:
        with contextlib.redirect_stdout(out7b):
            rc = sb.main(argv7b)
    finally:
        (issue_host.IssueHost._run, issue_host.detect, sb.project_root) = saved7b
    tag = " ".join(argv7b) or "real run"
    check(f"[{tag}] the sync exits 0 and says REFUSED, naming B103",
          (rc, "REFUSED" in out7b.getvalue(), "B103" in out7b.getvalue()), (0, True, True))
    check(f"[{tag}] and made NO host call at all", calls7b, [])
    check(f"[{tag}] the file is byte-for-byte untouched",
          (fix7b / "BACKLOG.md").read_text(encoding="utf-8"), dup7b)

print("\n8. B45 - the CHANGELOG gate has THREE states, and they do not behave the same")
# `uncovered` (there IS a CHANGELOG.md and nothing in it names the item) defers the whole
# close-and-drop. `no-changelog` (the project has none at all) does NOT - blocking there is a
# permanent stall, not a safety measure: 6 of the 9 tracked projects have no CHANGELOG.md, so
# the entry the gate waits for is one nobody is ever going to write.
its8 = items()
calls8 = []
issue_host.IssueHost._run, saved8 = fake_run(calls8), issue_host.IssueHost._run
saved8cc = backlog_file.changelog_status
backlog_file.changelog_status = lambda root, it: "uncovered"
try:
    host8 = issue_host.GitHubHost(Path("."), "github.com")
    log8 = sb.push(host8, its8, Path("."), "r",
                   {i["number"]: i for i in remote_norm()}, set(), False)
finally:
    issue_host.IssueHost._run = saved8
    backlog_file.changelog_status = saved8cc
check("uncovered: B1 was NOT closed on the host",
      ("issue", "close", "11") in [c[:3] for c in calls8], False)
check("uncovered: B1 is still in the item list - push() kept it, not dropped it",
      [i["n"] for i in its8], [1, 2, 3, 4])
check("uncovered: a log line names B1 and cites B45",
      any("B1" in ln and "B45" in ln for ln in log8), True)

its8b = items()
calls8b = []
issue_host.IssueHost._run, saved8b = fake_run(calls8b), issue_host.IssueHost._run
backlog_file.changelog_status = lambda root, it: "no-changelog"
try:
    host8b = issue_host.GitHubHost(Path("."), "github.com")
    log8b = sb.push(host8b, its8b, Path("."), "r",
                    {i["number"]: i for i in remote_norm()}, set(), False)
finally:
    issue_host.IssueHost._run = saved8b
    backlog_file.changelog_status = saved8cc
check("no-changelog: B1 IS closed on the host - the gate does not stall forever",
      ("issue", "close", "11") in [c[:3] for c in calls8b], True)
check("no-changelog: B1 is dropped from the item list",
      [i["n"] for i in its8b], [2, 3, 4])
check("no-changelog: but it SAYS the record could not be verified, naming B45",
      any("B1" in ln and "B45" in ln and "not" in ln.lower() for ln in log8b), True)

print("\n9. B37 — an item claiming an issue number the host does not have gets its own report")
check("known=None (host unreachable for the extra listing) reports nothing",
      sb.bogus_issue_report(items(), None), [])
its9 = items()  # B3/#13 and B4/#14 are open and claimed; #13 is real, #14 is not this time
check("no report when every claimed open issue is in the known set",
      sb.bogus_issue_report(its9, {11, 13, 14}), [])
report9 = sb.bogus_issue_report(its9, {11, 13})  # #14 (B4, open) now unknown to the host
check("names the item claiming the missing number", any("B4" in ln for ln in report9), True)
check("cites the issue number it claims", any("#14" in ln for ln in report9), True)
check("cites B37", any("B37" in ln for ln in report9), True)
check("a CLOSED item claiming a missing number is excluded (B1/#11, #11 absent here too)",
      any("B1" in ln for ln in sb.bogus_issue_report(its9, {13, 14})), False)

print("\n10. B76 — a reference elsewhere to an item about to be DROPPED gets reported, "
      "never rewritten")
fix76 = Path(tempfile.mkdtemp())
(fix76 / "NEXT.md").write_text(
    "## Decisions\n**D3. Some question** — answer: `here` · added `2026-09-01` "
    "· → `BACKLOG.md B46`\n", encoding="utf-8")
(fix76 / "CHANGELOG.md").write_text(
    "## 2026-09-01\n- did B46 (see B46 for detail)\n", encoding="utf-8")
(fix76 / "docs").mkdir()
(fix76 / "docs" / "notes.md").write_text("blocked by B46 here\n", encoding="utf-8")

report76 = sb.orphaned_pointers_report(fix76, {46})
check("cites B76 in the header line", "B76" in report76[0], True)
check("found the NEXT.md hit", any("NEXT.md" in ln and "B46" in ln for ln in report76), True)
# B92 (below): CHANGELOG.md is a HISTORY path now, excluded from the scan entirely — this
# exact fixture line ("did B46 (see B46 for detail)") is precisely the false-positive shape
# B92 exists to stop, so it must NOT appear here any more. See section 13 for the dedicated
# B92 coverage.
check("CHANGELOG.md is excluded from the scan (B92) — no hit from it any more",
      any("CHANGELOG.md" in ln for ln in report76), False)
check("found the docs/ hit", any("notes.md" in ln for ln in report76), True)
check("no dropped ids at all means no report, even with real hits sitting there",
      sb.orphaned_pointers_report(fix76, set()), [])
check("a dropped id that never appears anywhere produces no report",
      sb.orphaned_pointers_report(fix76, {99}), [])
# This fixture never wrote a BACKLOG.md at all, so "not re-grepped" here just means "not a
# candidate file" — B92 below puts BACKLOG.md back INTO the scan (for a different item's
# `blocked by Bn` line) with its own dedicated coverage; this line is kept only to show an
# absent file contributes no hit, not to claim the file is skipped in general any more.
check("no BACKLOG.md file in this fixture means no BACKLOG.md hit either",
      any(ln.strip().startswith("· BACKLOG.md") for ln in report76[1:]), False)

(fix76 / "docs" / "notes.md").write_text("blocked by B460\n",
                                         encoding="utf-8")
check("B460 is not mistaken for the dropped id 46 (word boundary correctness)",
      any("notes.md" in ln for ln in sb.orphaned_pointers_report(fix76, {46})), False)

print("\n11. B76 wired into main() — the id it reports is exactly what push() just dropped")
# Goes through the SAME `run()` harness as every other main()-level test in this file: every
# host call and every file read/write is stubbed, so this touches no real file anywhere
# (see `run()`'s docstring-equivalent comment above it). Only `orphaned_pointers_report`
# itself is additionally intercepted here, to capture what main() actually passed it.
seen_dropped = []
saved11_op = sb.orphaned_pointers_report
sb.orphaned_pointers_report = lambda root, dropped: seen_dropped.append(set(dropped)) or []
try:
    rc, calls11, written11 = run([])
finally:
    sb.orphaned_pointers_report = saved11_op
check("main() ran clean", rc, 0)
check("B1 (n=1) is the only item push() drops in the default fixture, and that's exactly "
      "what got passed to the B76 report", seen_dropped, [{1}])

print("\n12. B84 — BACKLOG.md's heading is never derived from the checkout directory's name")
fix84 = Path(tempfile.mkdtemp())
(fix84 / "BACKLOG.md").write_text("# BACKLOG — real-project\n\nbody\n", encoding="utf-8")
check("an existing heading is read back verbatim",
      sb._existing_heading_project(fix84), "real-project")

empty84 = Path(tempfile.mkdtemp())
check("no BACKLOG.md at all reads as no existing heading",
      sb._existing_heading_project(empty84), "")
(empty84 / "BACKLOG.md").write_text("not a heading line at all\n\nbody\n", encoding="utf-8")
check("a file whose first line isn't `# BACKLOG — ...` also reads as no existing heading",
      sb._existing_heading_project(empty84), "")

print("\n12a. `_project_name` derives a NEW heading from git's own common dir, "
      "never `Path(root).name`")
main_repo = Path(tempfile.mkdtemp()) / "atlas"
main_repo.mkdir()
common_git = main_repo / ".git"                  # what a WORKTREE's common-dir resolves to
saved_git = issue_host._git
issue_host._git = lambda root, *a: (
    str(common_git) if a[:2] == ("rev-parse", "--git-common-dir") else "")
try:
    worktree_dir = Path(tempfile.mkdtemp()) / "decisions"   # named like a branch, on purpose
    worktree_dir.mkdir()
    got = sb._project_name(worktree_dir)
    check("the worktree's OWN directory name ('decisions') is NOT what gets used",
          got != "decisions", True)
    check("the MAIN checkout's directory name is used instead", got, "atlas")
finally:
    issue_host._git = saved_git

print("12b. a normal (non-worktree) checkout still names itself from its own directory")
saved_git = issue_host._git
issue_host._git = lambda root, *a: (
    ".git" if a[:2] == ("rev-parse", "--git-common-dir") else "")
try:
    normal_root = Path(tempfile.mkdtemp()) / "agent-reentry"
    normal_root.mkdir()
    check("a relative common-dir (normal checkout) still resolves to the checkout's own name",
          sb._project_name(normal_root), "agent-reentry")
finally:
    issue_host._git = saved_git

print("12c. git unreachable falls back to the pre-B84 behaviour — never worse than before")
saved_git = issue_host._git
issue_host._git = lambda root, *a: ""
try:
    fallback_root = Path(tempfile.mkdtemp()) / "whatever-name"
    fallback_root.mkdir()
    check("falls back to Path(root).name when git cannot answer at all",
          sb._project_name(fallback_root), "whatever-name")
finally:
    issue_host._git = saved_git

print("\n12d. end-to-end through a real (unmocked) backlog_file.write: a sync run from a "
      "directory named like a worktree keeps the file's OWN heading")
fix84e = Path(tempfile.mkdtemp()) / "decisions"      # named like a worktree, on purpose
fix84e.mkdir()
(fix84e / "BACKLOG.md").write_text(
    "# BACKLOG — atlas\n\n"
    "## B1. Something worth doing\n"
    "`Sonnet 5` · effort `medium` · `AFK/Auto` · added 2026-09-01\n\nbody\n",
    encoding="utf-8")
calls84e = []
saved84e = (issue_host.IssueHost._run, issue_host.detect, sb.project_root)
issue_host.IssueHost._run = fake_run(calls84e)
issue_host.detect = lambda root, override="": (
    issue_host.GitHubHost(Path("."), "github.com"), "")
sb.project_root = lambda: fix84e
try:
    rc = sb.main([])
finally:
    (issue_host.IssueHost._run, issue_host.detect, sb.project_root) = saved84e
after84e = (fix84e / "BACKLOG.md").read_text(encoding="utf-8")
check("the real sync exits clean", rc, 0)
check("the heading stays 'atlas' -- never 'decisions', the fixture directory's own name",
      after84e.splitlines()[0], "# BACKLOG — atlas")

print("\n13. B92 — a HISTORICAL citation is not a stale pointer; a LIVE one still is")
# Part A: `_is_historical_path` as a pure function, independent of what the report actually
# walks — this is the only way to pin the `skills/*/references/incidents.md` shape, because
# in THIS repo that file sits at `plugins/cairn/skills/wrap/references/incidents.md` (six
# segments from the project root), not the four a root-level `skills/` folder would need, and
# `orphaned_pointers_report`'s candidate list below never walks `plugins/` at all.
check("CHANGELOG.md (any case) is historical", sb._is_historical_path("CHANGELOG.md"), True)
check("docs/decisions.md is historical", sb._is_historical_path("docs/decisions.md"), True)
check("docs/Decisions.MD (case-insensitive) is historical",
      sb._is_historical_path("docs/Decisions.MD"), True)
check("docs\\decisions.md (backslash, as a Windows Path would render it) is historical",
      sb._is_historical_path("docs\\decisions.md"), True)
check("docs/review/2026-09-06-x.md is historical", sb._is_historical_path(
    "docs/review/2026-09-06-x.md"), True)
check("docs/review/archive/old.md (nested under review/) is historical",
      sb._is_historical_path("docs/review/archive/old.md"), True)
check("skills/wrap/references/incidents.md (root-level shape) is historical",
      sb._is_historical_path("skills/wrap/references/incidents.md"), True)
check("plugins/cairn/skills/wrap/references/incidents.md (THIS repo's actual nesting) "
      "is historical too — the shape match is depth-flexible",
      sb._is_historical_path("plugins/cairn/skills/wrap/references/incidents.md"), True)
check("NEXT.md is NOT historical", sb._is_historical_path("NEXT.md"), False)
check("BACKLOG.md is NOT historical", sb._is_historical_path("BACKLOG.md"), False)
check("README.md is NOT historical", sb._is_historical_path("README.md"), False)
check("briefs/x.md is NOT historical", sb._is_historical_path("briefs/x.md"), False)
check("a docs/ file that is not decisions.md or under review/ is NOT historical "
      "(docs/wrap-receipt-design.md — a real citation the path rule does not catch)",
      sb._is_historical_path("docs/wrap-receipt-design.md"), False)
check("incidents.md is only excluded under skills/<x>/references/, not anywhere named that",
      sb._is_historical_path("docs/incidents.md"), False)

# Part B: the full report, over a realistic post-close layout — everything the item's own
# measured B87/B99 closes actually produced, minus the id that changes (B87 here).
fix92 = Path(tempfile.mkdtemp())
(fix92 / "NEXT.md").write_text(
    "## Queue\n1. **Still calls it live** — blocked by B87\n", encoding="utf-8")
(fix92 / "CHANGELOG.md").write_text(
    "## 2026-09-06\n- closed B87: dangling-pointer follow-up shipped\n", encoding="utf-8")
(fix92 / "docs").mkdir()
(fix92 / "docs" / "decisions.md").write_text(
    "**D8. Some decision** — answer: `here` · added `2026-09-01` · → B87\n", encoding="utf-8")
(fix92 / "docs" / "review").mkdir()
(fix92 / "docs" / "review" / "2026-09-06-dossier.md").write_text(
    "# B87 archived review\nB87 shipped this cycle.\n", encoding="utf-8")
(fix92 / "docs" / "wrap-receipt-design.md").write_text(
    "This document's whole subject is B87.\n", encoding="utf-8")
(fix92 / "BACKLOG.md").write_text(
    "# BACKLOG — fixture\n\n"
    "## B87. The item being dropped\n"
    "`Sonnet 5` · effort `medium` · `AFK/Auto` · added 2026-09-01\n\nno other self-mention\n\n"
    "## B90. A different item\n"
    "`Opus 5` · effort `high` · `HITL/Auto` · added 2026-09-02 · blocked by B87\n\nbody\n",
    encoding="utf-8")
(fix92 / "README.md").write_text(
    "See the Queue — B87 is still open work.\n", encoding="utf-8")
(fix92 / "briefs").mkdir()
(fix92 / "briefs" / "x.md").write_text(
    "This brief still says: see B87 for the design.\n", encoding="utf-8")

report92 = sb.orphaned_pointers_report(fix92, {87})
check("CHANGELOG.md's closing sentence produces no hit (path excludes it outright)",
      any("CHANGELOG.md" in ln for ln in report92), False)
check("docs/decisions.md produces no hit (historical path)",
      any("decisions.md" in ln for ln in report92), False)
check("docs/review/**, including the archived dossier, produces no hit (historical path)",
      any("dossier" in ln for ln in report92), False)
check("BACKLOG.md's OWN heading for B87 (the item being dropped) produces no hit",
      any("BACKLOG.md:3" in ln for ln in report92), False)
check("a DIFFERENT BACKLOG.md item's 'blocked by B87' line still fires — BACKLOG.md is "
      "back in the scan (B92) for exactly this case",
      any("BACKLOG.md" in ln and "B87" in ln for ln in report92), True)
check("NEXT.md's live 'blocked by B87' Queue line still fires",
      any("NEXT.md" in ln for ln in report92), True)
check("README.md naming B87 in a sentence is a citation (B21) -- no hit",
      any("README.md" in ln for ln in report92), False)
check("a brief saying 'see B87 for the design' is a citation (B21) -- no hit",
      any("x.md" in ln for ln in report92), False)
# `docs/wrap-receipt-design.md` is deliberately NOT on the excluded-path list (a normal docs/
# file, not docs/decisions.md or under docs/review/) and its one line has no closing token
# either -- so it is exactly the case the item's spec calls out as correctly STILL firing: a
# real citation the path rule alone does not catch. Left undone on purpose; see the dossier's
# "What was left undone" section for why a token guess was rejected as the primary fix.
check("docs/wrap-receipt-design.md (not on the path exclusion list, no closing token) "
      "is a prose citation, so B21's shape rule now silences it -- the old accepted gap",
      any("wrap-receipt-design.md" in ln for ln in report92), False)
check("precision on this realistic post-close fixture: exactly 2 hit lines (NEXT.md's "
      "Queue line and BACKLOG.md's cross-item `blocked by` line) plus the one header line -- "
      "the README sentence, the brief, the design doc and every history file no longer count",
      len(report92) - 1, 2)

print("\n14. B76's ORIGINAL case still fires loudly: ids named as OPEN work in NEXT.md")
fix76b = Path(tempfile.mkdtemp())
(fix76b / "NEXT.md").write_text(
    "## Queue\n"
    "1. **Old item A** — Sonnet 5 · medium · AFK/Auto  → [brief](briefs/a.md)\n"
    "2. **Old item B, blocked by B12** — Opus 5 · high · HITL/Auto\n",
    encoding="utf-8")
report76b = sb.orphaned_pointers_report(fix76b, {12})
check("an id still named as live Queue work is reported, exactly the B76 motivating case",
      any("NEXT.md" in ln and "B12" in ln for ln in report76b), True)

print("\n15. B13 — a sync whose ONLY action is a file writes the number back to disk")
# The live run that lost #129 did nothing but file: no close, no pull, no re-body. So this is
# that run exactly — a real fixture file, the real parse() and write(), a host whose open list
# is empty (nothing to pull) and whose create prints a URL — and the assertion is on the FILE,
# not on the in-memory item list.


def fake_run_b13(calls, open_issues=(), all_issues=None, created=129):
    """`_run` for B13: a controllable open list, any-state list, and create number."""
    def _run(self, *args, **_):
        calls.append(tuple(args))
        if args[:2] == ("repo", "view"):
            return json.dumps({"nameWithOwner": "example-user/fixture",
                               "hasIssuesEnabled": True,
                               "owner": {"login": "example-user"}}), ""
        if args[:2] == ("issue", "list"):
            state = args[args.index("--state") + 1] if "--state" in args else "open"
            rows = list(open_issues) if state == "open" else list(
                all_issues if all_issues is not None else open_issues)
            return json.dumps(rows), ""
        if args[:2] == ("issue", "create"):
            return f"https://github.com/example-user/fixture/issues/{created}\n", ""
        return "", ""
    return _run


def run_fixture(fix, runner, argv=()):
    saved = (issue_host.IssueHost._run, issue_host.detect, sb.project_root)
    issue_host.IssueHost._run = runner
    issue_host.detect = lambda root, override="": (
        issue_host.GitHubHost(Path("."), "github.com"), "")
    sb.project_root = lambda: fix
    try:
        return sb.main(list(argv))
    finally:
        (issue_host.IssueHost._run, issue_host.detect, sb.project_root) = saved


fix13 = Path(tempfile.mkdtemp())
(fix13 / "BACKLOG.md").write_text(
    "# BACKLOG — fixture\n\n"
    "## B5. A fresh item nobody has filed yet\n"
    "`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-01`\n\nbody text\n",
    encoding="utf-8")
calls13 = []
rc = run_fixture(fix13, fake_run_b13(calls13))
check("the file-only sync exits clean", rc, 0)
check("it filed exactly one issue and made no other write",
      [c[:2] for c in writes(calls13)], [("issue", "create")])
check("the number is ON DISK after the run",
      [(i["n"], i["issue"]) for i in backlog_file.parse(fix13)], [(5, 129)])
check("...in the fields line itself",
      "issue `#129`" in (fix13 / "BACKLOG.md").read_text(encoding="utf-8"), True)

print("\n16. B13 — `closed, never synced` is NOT dropped when an open issue carries its title")
# "Never filed" and "filed, number lost" have identical file signatures: a closed item with no
# `issue` field. The drop is only safe for the first. So before dropping, match the title
# against the OPEN listing; a match means the number was lost — write it back, close it, and
# record the close exactly as the ordinary path does. Otherwise the next pull re-imports the
# item's own issue as new work (the live phantom).
lost = {"n": 7, "title": "Filed but the number was lost", "model": None, "effort": None,
        "attend": "AFK", "mode": None, "added": "2026-09-01", "issue": None, "queued": False,
        "inbound": False, "closed": "2026-09-09", "text": "t", "body": []}
never = dict(lost, n=8, title="Genuinely never filed")
remote16 = {129: {"number": 129, "title": "Filed but the number was lost", "body": "",
                  "author": "example-user", "labels": ["backlog"]}}
calls16, closed16 = [], set()
saved16 = (issue_host.IssueHost._run, backlog_file.changelog_status)
issue_host.IssueHost._run = fake_run_b13(calls16)
backlog_file.changelog_status = lambda root, it: "covered"
try:
    its16 = [dict(lost), dict(never)]
    log16 = sb.push(issue_host.GitHubHost(Path("."), "github.com"), its16, Path("."), "r",
                    remote16, closed16, False)
finally:
    (issue_host.IssueHost._run, backlog_file.changelog_status) = saved16
check("the title-matched issue #129 was CLOSED on the host",
      ("issue", "close", "129") in [c[:3] for c in calls16], True)
check("and #129 is handed to pull() as just-closed, so it is not re-imported", closed16, {129})
check("the log names the recovered number and B13",
      any("#129" in ln and "B7" in ln and "B13" in ln for ln in log16), True)
check("the genuinely never-filed item is still dropped as before",
      any("dropped B8 (closed, never synced)" in ln for ln in log16), True)
check("both leave the file (one closed, one never synced)", its16, [])

print("16a. an ambiguous title match (two open issues) refuses, keeps the item, closes nothing")
remote16a = dict(remote16)
remote16a[130] = dict(remote16[129], number=130)
calls16a, closed16a = [], set()
saved16a = (issue_host.IssueHost._run, backlog_file.changelog_status)
issue_host.IssueHost._run = fake_run_b13(calls16a)
backlog_file.changelog_status = lambda root, it: "covered"
try:
    its16a = [dict(lost)]
    log16a = sb.push(issue_host.GitHubHost(Path("."), "github.com"), its16a, Path("."), "r",
                     remote16a, closed16a, False)
finally:
    (issue_host.IssueHost._run, backlog_file.changelog_status) = saved16a
check("no close call", [c for c in calls16a if c[:2] == ("issue", "close")], [])
check("the item is kept", [i["n"] for i in its16a], [7])
check("and the log names both candidates", any("#129" in ln and "#130" in ln
                                               for ln in log16a), True)

print("16b. host unreachable (remote=None): the drop refuses rather than guessing")
its16b = [dict(lost)]
log16b = sb.push(issue_host.GitHubHost(Path("."), "github.com"), its16b, Path("."), "r",
                 None, set(), True)
check("kept, because 'never filed' cannot be told from 'number lost' without the host",
      [i["n"] for i in its16b], [7])
check("and says so", any("B7" in ln and "B13" in ln for ln in log16b), True)

print("16c. dry run with a title match reports a would-close and hands the number to pull")
closed16c = set()
its16c = [dict(lost)]
log16c = sb.push(issue_host.GitHubHost(Path("."), "github.com"), its16c, Path("."), "r",
                 remote16, closed16c, True)
check("would close #129", any("would close #129" in ln for ln in log16c), True)
check("pull is told to skip it", closed16c, {129})

print("16d. end to end: the live incident's second run no longer re-imports #129 as new work")
fix16 = Path(tempfile.mkdtemp())
(fix16 / "BACKLOG.md").write_text(
    "# BACKLOG — fixture\n\n"
    "## B7. Filed but the number was lost\n"
    "`AFK` · added `2026-09-01` · closed `2026-09-09`\n\nbody\n", encoding="utf-8")
open16 = [{"number": 129, "title": "Filed but the number was lost", "body": "old",
           "author": {"login": "example-user"}, "labels": [{"name": "backlog"}]}]
calls16d = []
saved16d = backlog_file.changelog_status
backlog_file.changelog_status = lambda root, it: "covered"
try:
    rc = run_fixture(fix16, fake_run_b13(calls16d, open_issues=open16))
finally:
    backlog_file.changelog_status = saved16d
check("exit 0", rc, 0)
check("#129 was closed", ("issue", "close", "129") in [c[:3] for c in calls16d], True)
check("no phantom item was pulled back in", backlog_file.parse(fix16), [])

print("\n17. B13 — `fixed` is a closing word too: a line saying B46 was fixed is a citation")
fix17 = Path(tempfile.mkdtemp())
(fix17 / "NEXT.md").write_text("- B46 fixed in the last release\n- blocked by B46\n",
                               encoding="utf-8")
report17 = sb.orphaned_pointers_report(fix17, {46})
check("the 'fixed' line is exempt", any("fixed" in ln for ln in report17), False)
check("the live pointer on the next line still fires",
      any("NEXT.md:2" in ln for ln in report17), True)
check("'prefixed' is not the word 'fixed' (word boundary)",
      bool(sb._CLOSING_TOKEN_RE.search("prefixed B46")), False)

print("\n18. B72 — a pulled issue body can never be read back as file structure")
cb = sb._contain_body
check("`## 1.` sub-heading is demoted two levels",
      cb("intro\n## 1. First\ntext"), "intro\n#### 1. First\ntext")
check("`#` becomes `###`, `####` becomes `######`, `#####` and `######` cap at six",
      cb("# a\n#### b\n##### c\n###### d"), "### a\n###### b\n###### c\n###### d")
check("an empty heading line (`##` alone) is demoted too", cb("x\n##\ny"), "x\n####\ny")
check("up to three leading spaces is still a heading, and keeps its indent",
      cb("x\n   ## 2. Indented"), "x\n   #### 2. Indented")
check("`#hashtag` and `#69` with no space are prose, untouched",
      cb("#hashtag\n#69 is the issue"), "#hashtag\n#69 is the issue")
check("a four-space-indented `##` is demoted too, keeping its indent",
      cb("x\n    ## code"), "x\n    #### code")
check("a body whose FIRST line is indented code `## B12.` cannot reach column 0 after strip",
      cb("    ## B12. Old item\n    `Opus 5` · issue `#5`\nrest"),
      "#### B12. Old item\n    `Opus 5` · issue `#5`\nrest")
check("...nor after leading blank lines and a tab",
      cb("\n\n\t## 2. x"), "#### 2. x")
check("a no-break space after the hashes (pasted from a web page) is still a heading",
      cb("## 1. First"), "#### 1. First")
check("`##\\u00a0` (NBSP straight after the hashes) is demoted too",
      cb("x\n## 1. First"), "x\n#### 1. First")
check("a marker split across two lines is defused too",
      cb("<!--\nnext-id: 999 -->"), "<!--\nnext-id (quoted): 999 -->")
check("a heading INSIDE a fence is quoted text and stays exactly as written",
      cb("```\n## 1. quoted\n```\nafter"), "```\n## 1. quoted\n```\nafter")
check("CRLF bodies (how GitHub stores them) are demoted and normalised to LF",
      cb("a\r\n## 2. Second\r\nb\r\n"), "a\n#### 2. Second\nb")
check("a quoted next-id marker no longer reads as a marker",
      cb("see <!-- next-id: 999 --> here"), "see <!-- next-id (quoted): 999 --> here")
check("B67: a quoted last-id marker (the new spelling) is defused too",
      cb("see <!-- last-id: 999 --> here"), "see <!-- last-id (quoted): 999 --> here")
check("...a marker inside a fence is left alone (the reader already ignores fenced text)",
      cb("~~~\n<!-- next-id: 999 -->\n~~~"), "~~~\n<!-- next-id: 999 -->\n~~~")
check("an unclosed ``` fence is closed with the same marker",
      cb("text\n```\n## inside"), "text\n```\n## inside\n```")
check("an unclosed ~~~ fence is closed with ~~~", cb("~~~\nx"), "~~~\nx\n~~~")
check("a body with nothing structural comes back unchanged",
      cb("please fix\n\n- a bullet\n"), "please fix\n\n- a bullet")
check("an empty or missing body stays empty", (cb(""), cb(None)), ("", ""))

print("18a. end to end: pull -> real write() -> parse(), the #69 incident shape")
fix72 = Path(tempfile.mkdtemp())
(fix72 / "BACKLOG.md").write_text(
    "# BACKLOG — fixture\n<!-- next-id: 70 -->\n\n"
    "## B70. Already here\n"
    "`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-01` · issue `#60`\n\nbody\n",
    encoding="utf-8")
its72 = backlog_file.parse(fix72)
remote72 = {i["number"]: i for i in issue_host.GitHubHost.normalise([
    {"number": 69, "title": "Wrap: two findings", "author": {"login": "example-user"},
     "labels": [], "body": "Intro.\r\n\r\n## 1. First finding\r\n\r\n  indented line\r\n\r\n"
                           "## 2. Second finding\r\n\r\nsee <!-- next-id: 500 -->\r\n"},
    {"number": 80, "title": "Unclosed fence", "author": {"login": "example-user"},
     "labels": [], "body": "log:\n```\n## B3. pasted\n"},
    {"number": 81, "title": "Pulled after the fence", "author": {"login": "example-user"},
     "labels": [], "body": "plain"},
    {"number": 82, "title": "Quotes <!-- next-id: 900 --> in its title",
     "author": {"login": "a-stranger"}, "labels": [],
     "body": "    ## B12. Old item\n    `Opus 5` · effort `high` · issue `#5`\n\nquoted from a file"},
])}
saved72 = backlog_file._origin_floor
backlog_file._origin_floor = lambda root, timeout=5: 0       # the fixture is not a git repo
try:
    log72 = sb.pull(fix72, its72, "example-user", remote72)
    backlog_file.write(fix72, its72, "fixture")
    after72 = backlog_file.parse(fix72)
    floor72 = backlog_file.read_last_id_marker(fix72)
    next72 = backlog_file.next_id(fix72)
finally:
    backlog_file._origin_floor = saved72
check("four issues pulled", len(log72), 4)
check("parse() sees exactly the five real items: no B1/B2 from the sub-headings, no B12 "
      "from an indented first line",
      [(i["n"], i["issue"]) for i in after72],
      [(70, 60), (71, 69), (72, 80), (73, 81), (74, 82)])
check("nothing in the file is an unreadable item heading", backlog_file.unparsed_headings(fix72), [])
check("the indented line between the sub-headings survives in B71's body",
      "  indented line" in after72[1]["text"], True)
check("the demoted sub-headings are still there, as `####`",
      "#### 1. First finding" in after72[1]["text"]
      and "#### 2. Second finding" in after72[1]["text"], True)
# The reader takes the MAX of every marker, so a live quoted 500 or 900 would win here.
check("neither the quoted body marker (500) nor the title marker (900) moved the floor",
      floor72, 74)
check("next_id() continues the series", next72, 75)
check("the indented `## B12.` stays in B74's body, demoted",
      "#### B12. Old item" in after72[4]["text"], True)
check("the item pulled AFTER an unclosed fence is still parsed, with its own text",
      after72[3]["title"] == "Pulled after the fence" and after72[3]["text"] == "plain", True)
check("the fenced `## B3.` stays verbatim inside B72's body",
      "## B3. pasted" in after72[2]["text"], True)

print("18b. end to end: owner and stranger bodies both pulled and contained, and a second sync "
      "changes nothing")
fix72b = Path(tempfile.mkdtemp())
(fix72b / "BACKLOG.md").write_text(
    "# BACKLOG — fixture\n<!-- next-id: 10 -->\n\n"
    "## B10. Already here\n"
    "`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-01` · issue `#1`\n\nbody\n",
    encoding="utf-8")
its72b = backlog_file.parse(fix72b)
remote72b = {i["number"]: i for i in issue_host.GitHubHost.normalise([
    {"number": 90, "title": "Owner, unclosed tilde fence", "author": {"login": "example-user"},
     "labels": [], "body": "## 1. Owner heading\n~~~\n## B4. pasted log\n"},
    {"number": 91, "title": "Stranger, unclosed backtick fence", "author": {"login": "a-stranger"},
     "labels": [], "body": "## 2. Their heading\n```\n<!-- next-id: 700 -->\n"},
    {"number": 92, "title": "Owner, pulled after both fences", "author": {"login": "example-user"},
     "labels": [], "body": "plain"},
])}
saved72b = backlog_file._origin_floor
backlog_file._origin_floor = lambda root, timeout=5: 0       # the fixture is not a git repo
try:
    log72b = sb.pull(fix72b, its72b, "example-user", remote72b)
    backlog_file.write(fix72b, its72b, "fixture")
    first72b = (fix72b / "BACKLOG.md").read_text(encoding="utf-8")
    after72b = backlog_file.parse(fix72b)
    # the next sync, from the file as written: nothing to pull, and nothing to rewrite
    log72b2 = sb.pull(fix72b, after72b, "example-user", remote72b)
    backlog_file.write(fix72b, after72b, "fixture")
    second72b = (fix72b / "BACKLOG.md").read_text(encoding="utf-8")
    floor72b = backlog_file.read_last_id_marker(fix72b)
finally:
    backlog_file._origin_floor = saved72b
check("all three pulled, the owner's two included", len(log72b), 3)
check("parse() sees the four real items, and only the stranger's is inbound",
      [(i["n"], i["issue"], i["inbound"]) for i in after72b],
      [(10, 1, False), (11, 90, False), (12, 91, True), (13, 92, False)])
check("the owner's heading is demoted like the stranger's",
      ("#### 1. Owner heading" in after72b[1]["text"],
       "#### 2. Their heading" in after72b[2]["text"]), (True, True))
check("each unclosed fence is closed with its own marker",
      (after72b[1]["text"].endswith("\n~~~"), after72b[2]["text"].endswith("\n```")),
      (True, True))
check("the item after both fences is parsed with its own text",
      (after72b[3]["title"], after72b[3]["text"]), ("Owner, pulled after both fences", "plain"))
check("nothing in the file is an unreadable item heading",
      backlog_file.unparsed_headings(fix72b), [])
check("the fenced marker (700) did not move the floor", floor72b, 13)
check("the second sync pulls nothing", log72b2, [])
check("...and writes the file back byte for byte (no second fence closer)",
      second72b == first72b, True)

print("18c. the review of f47bdba: a fence the FILE leaves open, and a newline in a title")
ct = sb._contain_title
check("a newline in a title collapses to a space", ct("Hello\n## 1. Stolen"), "Hello ## 1. Stolen")
check("so do CRLF, a line separator and a form feed, the breaks `splitlines()` reads",
      ct("a\r\nb c\x0cd"), "a b c d")
check("a title marker is still defused", ct("x <!-- next-id: 9 -->"), "x <!-- next-id (quoted): 9 -->")
check("`_fence_closer` names the opener's marker, or None when every fence closes",
      (sb._fence_closer(["~~~", "x"]), sb._fence_closer(["```", "x", "```"])), ("~~~", None))


def sync72c(head, remote):
    """One pull + write + parse on a fresh fixture whose B10 ends with `head`, then a
    second pull + write. Returns (log, items, file text, second log, second file text)."""
    fx = Path(tempfile.mkdtemp())
    (fx / "BACKLOG.md").write_text(
        "# BACKLOG — fixture\n<!-- next-id: 10 -->\n\n"
        "## B10. Already here\n"
        "`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-01` · issue `#1`\n\n"
        + head, encoding="utf-8")
    saved = backlog_file._origin_floor
    backlog_file._origin_floor = lambda root, timeout=5: 0   # the fixture is not a git repo
    try:
        its = backlog_file.parse(fx)
        lg = sb.pull(fx, its, "example-user", remote)
        backlog_file.write(fx, its, "fixture")
        first = (fx / "BACKLOG.md").read_text(encoding="utf-8")
        after = backlog_file.parse(fx)
        lg2 = sb.pull(fx, after, "example-user", remote)
        backlog_file.write(fx, after, "fixture")
        second = (fx / "BACKLOG.md").read_text(encoding="utf-8")
        floor = backlog_file.read_last_id_marker(fx)
        unparsed = backlog_file.unparsed_headings(fx)
    finally:
        backlog_file._origin_floor = saved
    return lg, after, first, lg2, second, (floor, unparsed)


open_head = "intro\n```\npasted and never closed\n"
remote72c = {i["number"]: i for i in issue_host.GitHubHost.normalise([
    {"number": 93, "title": "Quotes a heading in a fence", "author": {"login": "example-user"},
     "labels": [], "body": "```\n## 1. Quoted heading\n```\n"}])}
lg, after, first, lg2, second, (floor, unparsed) = sync72c(open_head, remote72c)
check("the open fence at the end of B10 is reported as closed before the append",
      lg[0].startswith("  · closed a fence left open at the end of B10"), True)
check("parse() sees B10 and the new B11 with its issue number, and no item 1",
      [(i["n"], i["issue"]) for i in after], [(10, 1), (11, 93)])
check("B10 keeps its pasted text, now with a closing fence",
      after[0]["text"], "intro\n```\npasted and never closed\n```")
check("the quoted heading stays verbatim, inside B11's own fence",
      after[1]["text"], "```\n## 1. Quoted heading\n```")
check("nothing in the file is an unreadable item heading", unparsed, [])
check("the second sync pulls nothing, so the issue is not minted again", lg2, [])
check("...the floor stays at 11", floor, 11)
check("...and the file comes back byte for byte", second == first, True)

lg, after, _, lg2, _, _ = sync72c("balanced\n", {})
check("control: nothing to pull means no fence is touched", (lg, after[0]["text"]), ([], "balanced"))

remote72t = {i["number"]: i for i in issue_host.GitHubHost.normalise([
    {"number": 94, "title": "Hello\n## 1. Stolen", "author": {"login": "example-user"},
     "labels": [], "body": "plain"}])}
lg, after, _, lg2, _, _ = sync72c("plain\n", remote72t)
check("a newline in a pulled title cannot make item 1 steal the issue",
      [(i["n"], i["title"], i["issue"]) for i in after],
      [(10, "Already here", 1), (11, "Hello ## 1. Stolen", 94)])
check("...and the second sync pulls nothing", lg2, [])

print("\n19. B9 - --root names the project, and the run says which one it answered for")
check("--root is parsed", sb._parse_args(["--root", "somewhere"]).root, "somewhere")
check("no --root defaults to None", sb._parse_args([]).root, None)

fix9 = Path(tempfile.mkdtemp())
(fix9 / "BACKLOG.md").write_text(
    "# BACKLOG — fixture\n\n"
    "## B5. A fresh item nobody has filed yet\n"
    "`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-01`\n\nbody text\n",
    encoding="utf-8")
wrong9 = Path(tempfile.mkdtemp())          # what the session stamp would have answered with


def _stamp_must_not_be_read():
    raise AssertionError("project_root() consulted although --root was given")


calls9 = []
saved9 = (issue_host.IssueHost._run, issue_host.detect, sb.project_root)
issue_host.IssueHost._run = fake_run_b13(calls9)
issue_host.detect = lambda root, override="": (issue_host.GitHubHost(Path("."), "github.com"), "")
sb.project_root = _stamp_must_not_be_read
import io                                                  # noqa: E402
import contextlib                                          # noqa: E402
out9 = io.StringIO()
try:
    with contextlib.redirect_stdout(out9):
        rc9 = sb.main(["--root", str(fix9)])
finally:
    (issue_host.IssueHost._run, issue_host.detect, sb.project_root) = saved9
check("--root run exits 0 without asking the session stamp", rc9, 0)
check("it synced the --root project: the number is in ITS BACKLOG.md",
      [(i["n"], i["issue"]) for i in backlog_file.parse(fix9)], [(5, 129)])
check("the first line names the root and says it came from --root",
      out9.getvalue().splitlines()[0], "backlog sync root: %s (from --root)" % fix9.resolve())
check("an explicit --root never warns about the cwd", "WARNING" in out9.getvalue(), False)

rep = sb._root_report(wrong9, "session-stamp", fix9)
check("a root that is not the shell's git repo is a REFUSAL naming both",
      (len(rep), "REFUSED" in rep[1], str(wrong9) in rep[1], str(fix9) in rep[1]),
      (2, True, True, True))
check("it suggests --root with the repo the shell is in", "--root %s" % fix9 in rep[1], True)

# The refusal end to end (2026-11-13). A worktree shell, a session stamp naming the main
# checkout: main() must stop before the parse, the host and the write. It used to warn and go on,
# and rewrote the main checkout's BACKLOG.md from a stale copy under a parallel session.
(wrong9 / "BACKLOG.md").write_text((fix9 / "BACKLOG.md").read_text(encoding="utf-8"),
                                   encoding="utf-8")
before9 = {d: (d / "BACKLOG.md").read_bytes() for d in (fix9, wrong9)}
calls9r = []
saved9r = (issue_host.IssueHost._run, issue_host.detect, sb.project_root,
           sb.project_root_source, sb._cwd_toplevel)
issue_host.IssueHost._run = fake_run_b13(calls9r)
issue_host.detect = lambda root, override="": (issue_host.GitHubHost(Path("."), "github.com"), "")
sb.project_root = lambda: wrong9
sb.project_root_source = lambda: "session-stamp"
sb._cwd_toplevel = lambda cwd=None: fix9 if cwd is None else None
out9r = io.StringIO()
try:
    with contextlib.redirect_stdout(out9r):
        rc9r = sb.main([])
finally:
    (issue_host.IssueHost._run, issue_host.detect, sb.project_root,
     sb.project_root_source, sb._cwd_toplevel) = saved9r
check("a stamp root in another repo exits 0 (a wrap never fails over the backlog)", rc9r, 0)
check("... and REFUSES, naming both paths and --root",
      ("REFUSED" in out9r.getvalue(), str(wrong9) in out9r.getvalue(),
       "--root %s" % fix9 in out9r.getvalue()), (True, True, True))
check("... with no host call at all", calls9r, [])
check("... and neither BACKLOG.md touched",
      {d: (d / "BACKLOG.md").read_bytes() for d in (fix9, wrong9)} == before9, True)
check("the same root as the shell's repo is quiet",
      len(sb._root_report(fix9, "cwd", fix9)), 1)
check("no git repo at the cwd is quiet too", len(sb._root_report(wrong9, "env", None)), 1)

print("\n19. B21 -- the id's SYNTACTIC POSITION decides: pointer shapes fire, citation shapes do not")
fix21 = Path(tempfile.mkdtemp())
(fix21 / "docs").mkdir()
pointer_lines21 = {
    "link-text": "- see the item [B46](BACKLOG.md) for detail",
    "link-target": "- brief: [the plan](briefs/B46.md)",
    "blocked-by field": "**D2. Q** · added `2026-09-01` · blocked by B46",
    "blocked-by list": "- thing · blocked by W1, B46",
    "blocked-on field": "- thing · Blocked on B46",
    "arrow": "**D3. Q** — answer: `here` · → B46",
    "arrow with path": "**D4. Q** · → `BACKLOG.md B46`",
    "ascii arrow": "- thing -> BACKLOG.md B46",
}
citation_lines21 = {
    "Related:": "**Related:** B46, B6 (same mechanism)",
    "see": "Raised again later; see B46 for the history.",
    "same as": "This is the same as B46 but for Cursor.",
    "family as": "Same family as B46.",
    "parenthesised": "The old reader (B46) did this differently.",
    "plain sentence": "B46 was the first attempt and it is why we do this.",
    "a longer id": "blocked by B460",
}
for label, ln in pointer_lines21.items():
    (fix21 / "docs" / "p.md").write_text(ln + "\n", encoding="utf-8")
    check("pointer shape reported: " + label,
          any("p.md:1" in x for x in sb.orphaned_pointers_report(fix21, {46})), True)
for label, ln in citation_lines21.items():
    (fix21 / "docs" / "p.md").write_text(ln + "\n", encoding="utf-8")
    check("citation shape NOT reported: " + label,
          sb.orphaned_pointers_report(fix21, {46}), [])
(fix21 / "docs" / "p.md").unlink()
(fix21 / "NEXT.md").write_text(
    "## Queue\n1. **Old item B46** — Opus · high\n\n## Watching\n"
    "1. a numbered line outside the Queue about B46\n", encoding="utf-8")
rep21 = sb.orphaned_pointers_report(fix21, {46})
check("Queue-section list line fires", any("NEXT.md:2" in x for x in rep21), True)
check("the same numbered shape outside ## Queue does not", any("NEXT.md:5" in x for x in rep21),
      False)

print("\n20. B98 - label_backlog run from a sibling repo REFUSES instead of labelling the stamp's")
stamp20, sib20 = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
for d in (stamp20, sib20):
    (d / ".git").mkdir()                   # what reentry_state.toplevel() looks for
calls20 = []
saved20 = (issue_host.IssueHost._run, issue_host.detect, lb.project_root,
           lb.project_root_source)
issue_host.IssueHost._run = lambda self, *a: (calls20.append(a), (json.dumps([]), ""))[1]
issue_host.detect = lambda root, override="": (issue_host.GitHubHost(Path(root), "github.com"), "")
lb.project_root = lambda: stamp20
lb.project_root_source = lambda: "session-stamp"
real_cwd20 = Path.cwd()


def _lb(args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        lb.main(args)
    return out.getvalue()


import os                                                  # noqa: E402

try:
    os.chdir(sib20)
    out20 = _lb(["--ensure"])
    check("a stamp root in another repo is REFUSED, naming both and --root",
          ("labels REFUSED" in out20, str(stamp20) in out20, "--root %s" % sib20.resolve() in out20),
          (True, True, True))
    check("... with no host call at all", calls20, [])
    out20 = _lb(["--ensure", "--dry-run", "--root", str(sib20)])
    check("--root names the repo and is not refused", "REFUSED" in out20, False)
    check("... and reaches the host", bool(calls20), True)
    os.chdir(stamp20)
    calls20.clear()
    check("standing in the stamp's own repo is not refused",
          "REFUSED" in _lb(["--ensure", "--dry-run"]), False)
finally:
    os.chdir(real_cwd20)
    (issue_host.IssueHost._run, issue_host.detect, lb.project_root,
     lb.project_root_source) = saved20

print("\n21. B149: --push ensures the labels itself, so a sync outside a wrap cannot skip it")
_calls21 = []
_base21 = fake_run(_calls21)


def _run21(self, *args, **kw):
    if args[:2] == ("label", "list"):
        _calls21.append(tuple(args))
        return json.dumps([]), ""
    return _base21(self, *args, **kw)


_orig_fr = fake_run
fake_run = lambda calls, cli="gh": _run21
try:
    rc21, calls21, _ = run(["--push", "--root", "."])
finally:
    fake_run = _orig_fr
_made21 = sorted({c[2] for c in _calls21 if c[:2] == ("label", "create")})
check("push creates the four labels first", _made21, ["afk", "backlog", "displaced", "hitl"])

print("\n22. B136: a write to BACKLOG.md DURING the sync's host calls is not reverted")
# The sync reads the file, spends minutes on host calls, then rewrites it. Seen 2026-11-06:
# another session's merge landed in between, and the rewrite un-closed eight items. Here the
# other write lands during `issue create`: it closes B6 and adds B8.
_f22 = "`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-01`"
fix22 = Path(tempfile.mkdtemp())
(fix22 / "BACKLOG.md").write_text(
    "# BACKLOG — fixture\n<!-- last-id: 7 -->\n\n"
    f"## B5. Needs filing\n{_f22}\n\nfive\n\n"
    f"## B6. Another session closes this mid-run\n{_f22} · issue `#60`\n\nsix\n\n"
    f"## B7. Closed here\n{_f22} · issue `#70` · closed `2026-09-02`\n\nseven\n",
    encoding="utf-8")
_open22 = [{"number": n, "title": t, "body": "", "author": {"login": a}, "labels": []}
           for n, t, a in ((60, "Another session closes this mid-run", "example-user"),
                           (70, "Closed here", "example-user"),
                           (80, "Filed by someone else", "a-stranger"))]
_calls22 = []
_base22 = fake_run_b13(_calls22, open_issues=_open22)


def _run22(self, *args, **kw):
    if args[:2] == ("issue", "create"):
        p = fix22 / "BACKLOG.md"
        text = p.read_text(encoding="utf-8").replace(
            f"{_f22} · issue `#60`", f"{_f22} · issue `#60` · closed `2026-09-03`")
        p.write_text(text + f"\n## B8. Added by the other session\n{_f22}\n\neight\n",
                     encoding="utf-8")
    return _base22(self, *args, **kw)


rc22 = run_fixture(fix22, _run22)
_by22 = {i["n"]: i for i in backlog_file.parse(fix22)}
check("exit 0", rc22, 0)
check("the other session's close of B6 survives", _by22.get(6, {}).get("closed"), "2026-09-03")
check("the other session's B8 survives", 8 in _by22, True)
check("this run's filing is written back", _by22.get(5, {}).get("issue"), 129)
check("this run's close still drops B7", 7 in _by22, False)
check("this run's pull lands after B8", (_by22.get(9) or {}).get("issue"), 80)

print("\n%s" % ("ALL PASS" if not fails else "FAILED: %s" % fails))
sys.exit(1 if fails else 0)

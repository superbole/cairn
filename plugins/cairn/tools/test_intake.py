"""Intake: every backlog item is tiered, deduped and routed when it arrives (B100).

    python plugins/cairn/tools/test_intake.py [<plugin root>]

Four parts, one file: untriaged items surface like INBOX bullets and the receipt counts them;
the sync never imports its own copies and adopts before it files; a look-alike and a
wrong-home item are warned about on arrival; a brief with open questions needs a Decisions
line. Everything runs in throwaway git repos under a temp dir, never the real files.
"""
import json, os, subprocess, sys, tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1
            else Path(__file__).resolve().parent.parent).resolve()
HOOKS = ROOT / "hooks"
sys.path.insert(0, str(HOOKS))
sys.path.insert(0, str(ROOT / "tools"))
NW = {"creationflags": 0x08000000} if os.name == "nt" else {}

base = Path(tempfile.mkdtemp(prefix="intake-"))
os.environ["CLAUDE_CONFIG_DIR"] = str(base / "cfg")

import backlog_file                                       # noqa: E402
import session_orientation as so                          # noqa: E402
import sync_backlog as sb                                 # noqa: E402
import wrap_receipt                                       # noqa: E402

fails = []


def check(name, got, want):
    ok = got == want
    print(("  ok   " if ok else "  FAIL ") + name + ("" if ok else f"   got={got!r} want={want!r}"))
    if not ok:
        fails.append(name)


def repo(name, files):
    r = base / name
    r.mkdir()
    for rel, text in files.items():
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        (r / rel).write_text(text, encoding="utf-8")
    for a in (("init", "-q"), ("add", "-A"),
              ("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init")):
        subprocess.run(("git", *a), cwd=r, capture_output=True, **NW)
    return r


TODAY = date.today().isoformat()
OLD = (date.today() - timedelta(days=90)).isoformat()
NEXT = "# NEXT — t\n\n## Queue\n\n1. **Thing** — Opus · high · HITL/Auto\n   Brief: x\n\n" \
       "## Decisions\n\n_None._\n\n## Watching\n\n_None._\n\n---\n\nAim: test.\n"
BACKLOG = f"""# BACKLOG — t
<!-- next-id: 4 -->

## B1. Fully tiered
`Opus` · effort `high` · `AFK/Auto` · added `{TODAY}` · issue `#1`
body

## B2. Pulled with no tier
`AFK` · added `{TODAY}` · issue `#2`
names `deploy_gate.py` and `_is_release_step`, which this repo does not have

## B3. Old and never judged
added `{OLD}` · issue `#3`
body
"""

print("\n1. untriaged(): derived from the fields, split at 30 days")
r1 = repo("r1", {"NEXT.md": NEXT, "BACKLOG.md": BACKLOG, "app.py": "x = 1\n"})
items = backlog_file.parse(r1)
recent, older = backlog_file.untriaged(items)
check("recent: the fresh pull", [i["n"] for i in recent], [2])
check("older: count only", [i["n"] for i in older], [3])
check("a queued item is not untriaged",
      backlog_file.untriaged([dict(items[1], queued=True)])[0], [])
line = " ".join(backlog_file.summary_lines(r1))
check("backlog line says 2 untriaged (1 older than 30d)",
      "2 untriaged (1 older than 30d)" in line, True)

print("\n2. the orientation lists recent ones and relays them first")
out = subprocess.run((sys.executable, str(HOOKS / "session_orientation.py")),
                     input=json.dumps({"source": "startup", "session_id": "s1"}),
                     cwd=r1, capture_output=True, text=True, encoding="utf-8",
                     env={**os.environ, "CLAUDE_PROJECT_DIR": str(r1),
                          "PYTHONIOENCODING": "utf-8"}, **NW).stdout
check("UNTRIAGED block names B2", "UNTRIAGED — 1 backlog item(s)" in out and
      "B2. Pulled with no tier" in out, True)
check("B3 (older) is not listed", "B3. Old and never judged" in out, False)
check("a recent untriaged item is RELAY FIRST", "RELAY FIRST" in out, True)
check("its wrong-home question is shown", "Wrong home?" in out, True)

print("\n3. the receipt's inbox step counts recent untriaged items")
st = wrap_receipt.steps(r1, None)["inbox"]
check("skipped while B2 is untiered", (st["state"], "B2" in st["detail"]), ("skipped", True))
(r1 / "BACKLOG.md").write_text(BACKLOG.replace(
    "`AFK` · added", "`Sonnet` · effort `medium` · `AFK/Auto` · added"), encoding="utf-8")
check("n/a once it is tiered and there is no INBOX.md",
      wrap_receipt.steps(r1, None)["inbox"]["state"], "n/a")

print("\n4. similar(): this repo's own duplicate pairs, and no noise")
mk = lambda n, t: {"n": n, "title": t, "text": "", "closed": None}
pairs = [
    ("The wrap's `Next:` handle only ever names a Queue item, even when DUE watches are "
     "the better next thing",) * 2,
    ("\"Commits since the last wrap\" ignores wraps made on another machine",
     "\"Did not finish cleanly\" fires on commits made on ANOTHER machine, so a user who "
     "always wraps still sees it"),
    ("`sync_backlog.py` and `validate_next.py` answer for the SESSION's repo, not the one "
     "they're run in",
     "`sync_backlog.py` run from a sibling repo silently syncs the SESSION's project"),
]
code = "reads `CLAUDE_PROJECT_DIR`, like `check_repos.py` does"   # B9/B98: the bodies tip it
for a, b in pairs:
    check(f"flags: {a[:40]}…", len(backlog_file.similar(
        dict(mk(1, a), text=code), [dict(mk(2, b), text=code)])), 1)
check("does not flag two unrelated wrap items",
      backlog_file.similar(mk(1, "A wrap that skips the backlog sync is unfinished"),
                           [mk(2, "The wrap's receipt reads OPEN after a held push")]), [])

print("\n5. foreign_refs(): wrong home")
check("names only code this repo lacks",
      backlog_file.foreign_refs(r1, items[1]), ["deploy_gate.py", "_is_release_step"])
check("silent when one named file exists",
      backlog_file.foreign_refs(r1, {"title": "x", "text": "`app.py` and `deploy_gate.py`"}), [])
check("silent when nothing code-like is named",
      backlog_file.foreign_refs(r1, {"title": "x", "text": "`HITL/Auto` `.claude/settings.json`"}), [])

print("\n6. pull(): the sync's own copies are never imported")
FOOT = "\n\n_Synced from `BACKLOG.md` (item B{}) by the reentry plugin._"
its = [{"n": 1, "title": "One", "issue": 1, "text": "", "closed": None},
       {"n": 2, "title": "Two", "issue": None, "text": "", "closed": None}]
remote = {1: {"number": 1, "title": "One", "body": FOOT.format(1)},
          7: {"number": 7, "title": "One", "body": "x" + FOOT.format(1)},
          8: {"number": 8, "title": "Two", "body": "y" + FOOT.format(2)}}
r6 = repo("r6", {"BACKLOG.md": "# BACKLOG — t\n"})
log6 = sb.pull(r6, its, "me", remote)
check("nothing appended", [i["n"] for i in its], [1, 2])
check("#8 adopted as B2's issue", its[1]["issue"], 8)
check("#7 reported as a copy of B1", any("#7 is a copy of B1 (#1)" in l for l in log6), True)

print("\n7. push(): adopts a footer twin instead of filing")


class NoCreate:
    name = "stub"

    def create(self, *a):
        raise AssertionError("create called")


its7 = [{"n": 5, "title": "Five", "issue": None, "text": "", "closed": None}]
log7 = sb.push(NoCreate(), its7, r6, "o/r", {9: {"number": 9, "title": "x",
                                                  "body": FOOT.format(5)}})
check("B5 takes #9, no create", (its7[0]["issue"], [i["n"] for i in its7]), (9, [5]))
check("logged as an adoption", any("adopted it (B92)" in l for l in log7), True)

print("\n8. intake_report(): what arrived this run")
its8 = [mk(1, pairs[1][0]) | {"issue": 1, "model": "Opus", "effort": "high", "attend": "AFK"},
        mk(2, pairs[1][1]) | {"issue": 2, "model": None, "effort": None, "attend": None}]
rep = sb.intake_report(r1, its8, {1}, set())
check("look-alike warned", any("B2 looks like B1" in l for l in rep), True)
check("untiered pull named", any("no model, effort or attendance: B2" in l for l in rep), True)
check("nothing for an unchanged run", sb.intake_report(r1, its8, {1, 2}, set()), [])

print("\n9. open_question_briefs(): a groom's questions need a Decisions line")
r9 = repo("r9", {
    "BACKLOG.md": f"# BACKLOG — t\n\n## B4. Groomed\n`Opus` · effort `high` · `HITL/Plan` · "
                  f"added `{TODAY}`\nbody\n\n## B5. Done\n`Opus` · effort `high` · `HITL/Plan` "
                  f"· added `{TODAY}`\nbody\n",
    "docs/briefs/B4-afk-ready.md": "# B4 — x\n\n### Q1. One?\n\n### Q2. Two?\n\n"
                                   "## Stage 1 (once Q1 to Q2 are answered as recommended)\n",
    "docs/briefs/B5-afk-ready.md": "**Q1 answered 2026-11-08 (D9).**\n# B5 — y\n\n## Q1. One?\n",
    "docs/briefs/B6-afk-ready.md": "# B6 — closed item\n\n### Q1. One?\n",
})
check("B4 waits; B5 answered; B6's item is gone",
      so.open_question_briefs(r9, ""), ["docs/briefs/B4-afk-ready.md"])
check("a Decisions line naming B4 clears it",
      so.open_question_briefs(r9, "**D3. Answer B4's questions** — answer: `here`"), [])

# B171: only the bold title, or the brief's file name, names a brief
B4 = ["docs/briefs/B4-afk-ready.md"]
check("B4 in the link field is a passing mention",
      so.open_question_briefs(r9, "**D3. Pick a host** — answer: `here` · → `BACKLOG.md` B4"), B4)
check("B4 on a continuation line is a passing mention",
      so.open_question_briefs(r9, "**D3. Pick a host** — answer: `here`\n  blocks B4"), B4)
check("the brief's file name anywhere clears it",
      so.open_question_briefs(
          r9, "**D3. Pick** — answer: `here` · → `docs/briefs/B4-afk-ready.md`"), [])
check("a title in a later entry clears it",
      so.open_question_briefs(
          r9, "**D2. Pick** — answer: `here`\n**D3. Answer (B1, B4)** — answer: `here`"), [])
check("a title wrapped over two lines still names it",
      so.open_question_briefs(r9, "**D3. Answer the questions in\n  B4** — answer: `here`"), [])
check("bold on the id only: the first line is the subject",
      so.open_question_briefs(r9, "**D3.** Answer B4's questions — answer: `here`"), [])
check("B40 in a title does not name B4",
      so.open_question_briefs(r9, "**D3. Answer B40's questions** — answer: `here`"), B4)

print("\n%s" % ("ALL PASS" if not fails else "FAILED: %s" % fails))
sys.exit(1 if fails else 0)

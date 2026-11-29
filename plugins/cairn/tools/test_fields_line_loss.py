"""B12: a BACKLOG.md fields line is normalised on READ, and a rewrite that would lose a word REFUSES.

    python plugins/cairn/tools/test_fields_line_loss.py

WHY THIS EXISTS. Four items were once written with ASCII hyphens as the field separator instead of
the middot ` · `. The sync could not see `AFK/Auto` as a field, re-rendered each fields line
without it, printed a change count and exited 0. B102 (v1.68.1) kept a segment the parser has no
field for, but only on a middot line, and a word glued to a known field inside one segment was
still dropped. This file pins the B12 fix:

  1. `normalise_separators()`: ` - `, ` – `, ` — ` read as ` · ` on a line with no middot, never
     inside backticks, never on a line that already uses the middot
  2. the exact 2026-09-09 hyphen line parses every field and writes `AFK/Auto` back
  3. a dash-separated line with no `added` is still found as the fields line; a prose line with
     a spaced dash is not
  4. text glued to a known field in one segment is kept as its own segment
  5. `field_loss()` / `lossy_fields()` name what a rewrite would still drop (a repeated field)
  6. `write()` raises `FieldLoss` (an `Unreadable`), `force=True` escapes it
  7. `sync_backlog.main()` refuses before any host call and leaves the file untouched
  8. a canonical file still round-trips byte for byte, and a normalised one is stable

Every case runs on throwaway files under `tempfile.mkdtemp()`; nothing touches the repo's own
BACKLOG.md, a host, or the network.
"""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1
            else Path(__file__).resolve().parent.parent).resolve()
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "tools"))

import backlog_file                                    # noqa: E402
import issue_host                                      # noqa: E402
import sync_backlog as sb                              # noqa: E402

sb._cwd_toplevel = lambda cwd=None: None               # same pin as test_sync_flags.py

fails = []


def check(label, got, want):
    ok = got == want
    if not ok:
        fails.append(label)
    print(f"   {'ok  ' if ok else 'FAIL'} {label}" + ("" if ok else f"  got={got!r} want={want!r}"))


def _raises(fn):
    try:
        fn()
    except Exception as exc:
        return type(exc).__name__
    return None


def fixture(name, text):
    d = Path(tempfile.mkdtemp(prefix="fields-loss-%s-" % name))
    (d / "BACKLOG.md").write_text(text, encoding="utf-8")
    return d


def one_item(fields, body="Body text.", n=12, title="An item"):
    return f"# BACKLOG — fixture\n\n## B{n}. {title}\n{fields}\n{body}\n"


print("1. normalise_separators()")
ns = backlog_file.normalise_separators
check("spaced hyphens become middots",
      ns("`Sonnet 5` - effort `medium` - `AFK/Auto`"), "`Sonnet 5` · effort `medium` · `AFK/Auto`")
check("an em dash and an en dash too",
      ns("`Opus` — effort `high` – added `2026-09-09`"),
      "`Opus` · effort `high` · added `2026-09-09`")
check("a dash inside backticks is left alone",
      ns("`a - b` - effort `high`"), "`a - b` · effort `high`")
check("the hyphens inside a date and inside a word are not separators",
      ns("added `2026-09-09` - re-tiered"), "added `2026-09-09` · re-tiered")
check("a line that already uses the middot is returned unchanged, dashes and all",
      ns("`Opus` · added `2026-09-09` · **run on A - not B**"),
      "`Opus` · added `2026-09-09` · **run on A - not B**")

print("\n2. the 2026-09-09 hyphen line keeps AFK/Auto")
before = "`Sonnet 5` - effort `medium` - `AFK/Auto` - added `2026-09-09`"
fx = fixture("hyphen", one_item(before))
it = backlog_file.parse(fx)[0]
check("fields kept exactly as written", it["fields"], before)
check("model", it["model"], "Sonnet 5")
check("effort", it["effort"], "medium")
check("attendance and mode", (it["attend"], it["mode"]), ("AFK", "Auto"))
check("added", it["added"], "2026-09-09")
check("no extra segment invented", it["extra"], [])
check("the re-rendered line carries AFK/Auto, middot-separated",
      backlog_file.fields_line(it), "`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-09`")
check("field_loss() finds nothing", backlog_file.field_loss(it), [])
check("lossy_fields() finds nothing", backlog_file.lossy_fields(fx), [])
backlog_file.write(fx, backlog_file.parse(fx), "fixture")
check("after write(), AFK/Auto is still on the line",
      "`AFK/Auto`" in (fx / "BACKLOG.md").read_text(encoding="utf-8"), True)
check("and counts() sees one AFK item", backlog_file.counts(fx), (1, 1, 0))

print("\n3. which line is the fields line")
fx = fixture("no-added", one_item("`Sonnet` - effort `medium` - `HITL/Plan`"))
it = backlog_file.parse(fx)[0]
check("a dash line with no `added` is still the fields line when every segment is a field",
      (it["attend"], it["mode"], it["model"]), ("HITL", "Plan", "Sonnet"))
check("and it is not left in the body", it["text"], "Body text.")
prose = "Fix this - then that, and re-run."
fx = fixture("prose", f"# BACKLOG — fixture\n\n## B3. Prose first\n{prose}\nMore.\n")
it = backlog_file.parse(fx)[0]
check("a prose line with a spaced dash is NOT taken as the fields line", it["fields"], "")
check("it stays in the body", it["text"].splitlines()[0], prose)
check("and nothing is reported as loss", backlog_file.lossy_fields(fx), [])

print("\n4. text glued to a known field in one segment")
glued = "`Opus` · effort `high` **run on box-a** · added `2026-09-09`"
fx = fixture("glued", one_item(glued))
it = backlog_file.parse(fx)[0]
check("the effort is read", it["effort"], "high")
check("the glued text is kept as its own segment", it["extra"], ["**run on box-a**"])
check("no loss", backlog_file.field_loss(it), [])
backlog_file.write(fx, backlog_file.parse(fx), "fixture")
check("written back after the known fields",
      [ln for ln in (fx / "BACKLOG.md").read_text(encoding="utf-8").splitlines()
       if ln.startswith("`Opus`")][0],
      "`Opus` · effort `high` · added `2026-09-09` · **run on box-a**")
it = backlog_file.parse(fixture("bold", one_item("`Opus` · **queued** · added `2026-09-09`")))[0]
check("a leftover with no letter or digit (the `**` round `queued`) is not kept",
      (it["queued"], it["extra"]), (True, []))
it = backlog_file.parse(fixture("closed-note", one_item(
    "`Opus` · added `2026-09-01` · closed `2026-10-01` by the merge")))[0]
check("text after a closed date is kept", (it["closed"], it["extra"]),
      ("2026-10-01", ["by the merge"]))
it = backlog_file.parse(fixture("dash-content", one_item(
    "`Opus` · added `2026-09-09` · **run on A - not B**")))[0]
check("a dash inside an extra on a middot line stays one segment",
      it["extra"], ["**run on A - not B**"])

print("\n5. what a rewrite would still drop")
dup = "`Opus` · effort `high` · added `2026-09-09` · added `2026-09-10`"
fx = fixture("dup", one_item(dup, n=7))
it = backlog_file.parse(fx)[0]
check("a repeated field: the second value is lost", backlog_file.field_loss(it), ["10"])
lossy = backlog_file.lossy_fields(fx)
check("lossy_fields() names the item", len(lossy) == 1 and lossy[0].startswith("B7:"), True)
check("and the lost word", "`10`" in lossy[0], True)
check("case, backticks and field order are not loss", backlog_file.field_loss(
    backlog_file.parse(fixture("case", one_item("added 2026-09-09 · effort HIGH · `AFK/Auto` · `opus`")))[0]),
    [])
swallowed = "Seen on box-a · fixed later on box-b, see the notes."
it = backlog_file.parse(fixture("swallowed", f"# BACKLOG — fixture\n\n## B4. No fields line\n"
                                             f"{swallowed}\n"))[0]
check("an item with no fields line: a body line holding a middot is taken as the fields line "
      "(old rule), kept whole as extras, so nothing is lost",
      (it["fields"], backlog_file.field_loss(it)), (swallowed, []))
it = backlog_file.parse(fixture("issue-in-extra", one_item(
    "`Opus` · added `2026-09-09` · issue `#186` · **after issue #12 merges**")))[0]
check("a second issue number inside an extra is named as loss, not dropped silently",
      (it["issue"], backlog_file.field_loss(it)), (186, ["12"]))
check("an item with no fields line is never loss",
      backlog_file.field_loss({"n": 1, "fields": "", "added": None}), [])

print("\n6. write() refuses on loss")
check("write() raises FieldLoss",
      _raises(lambda: backlog_file.write(fx, backlog_file.parse(fx), "fixture")), "FieldLoss")
check("FieldLoss is an Unreadable, so existing callers refuse on it too",
      issubclass(backlog_file.FieldLoss, backlog_file.Unreadable), True)
check("the file is untouched", (fx / "BACKLOG.md").read_text(encoding="utf-8"), one_item(dup, n=7))
check("force=True is the escape hatch",
      _raises(lambda: backlog_file.write(fx, backlog_file.parse(fx), "fixture", force=True)), None)

print("\n7. the sync refuses before any host call")
fx = fixture("sync", one_item(dup, n=7))
calls = []


def _run(self, *args, **_):
    calls.append(tuple(args))
    if args[:2] == ("repo", "view"):
        return json.dumps({"nameWithOwner": "example-user/fixture", "hasIssuesEnabled": True,
                           "owner": {"login": "example-user"}}), ""
    return "[]", ""


saved = (issue_host.IssueHost._run, issue_host.detect, sb.project_root)
issue_host.IssueHost._run = _run
issue_host.detect = lambda root, override="": (issue_host.GitHubHost(Path("."), "github.com"), "")
sb.project_root = lambda: fx
import io                                              # noqa: E402
import contextlib                                      # noqa: E402
buf = io.StringIO()
try:
    with contextlib.redirect_stdout(buf):
        rc = sb.main([])
finally:
    (issue_host.IssueHost._run, issue_host.detect, sb.project_root) = saved
out = buf.getvalue()
check("exit 0 (a wrap never fails over the backlog)", rc, 0)
check("REFUSED is printed", "backlog sync REFUSED" in out, True)
check("the item is named", "B7:" in out, True)
check("no host call at all", calls, [])
check("the file is untouched", (fx / "BACKLOG.md").read_text(encoding="utf-8"), one_item(dup, n=7))

print("\n8. round trips")
canon = ("# BACKLOG — fixture\n<!-- next-id: 5 -->\n\n"
         "Everything worth doing that is NOT in `NEXT.md`'s Queue. Unbounded and unordered —\n"
         "the ordering that matters lives in the Queue, which is capped at 5 and refilled from here.\n\n"
         "Items marked `queued` are on the Queue right now and stay listed here until the work lands.\n"
         "Where the repo has GitHub Issues, `tools/sync_backlog.py` mirrors this file to them; the\n"
         "file is the writer and Issues is the copy that survives a lost machine.\n\n"
         "## B5. Canonical\n"
         "`Sonnet 5` · effort `medium` · `HITL/Auto` · added `2026-08-01` · issue `#42` · queued"
         " · **run on box-a**\nBody.\n")
fx = fixture("canon", canon)
backlog_file.write(fx, backlog_file.parse(fx), "fixture")
check("a canonical file round-trips byte for byte", (fx / "BACKLOG.md").read_text(encoding="utf-8"),
      canon)
fx = fixture("stable", one_item(before + " - see notes"))
backlog_file.write(fx, backlog_file.parse(fx), "fixture")
first = (fx / "BACKLOG.md").read_text(encoding="utf-8")
backlog_file.write(fx, backlog_file.parse(fx), "fixture")
check("a normalised file is stable on the second write",
      (fx / "BACKLOG.md").read_text(encoding="utf-8"), first)
check("and the trailing note survived as a segment", "· see notes" in first, True)

print()
if fails:
    print("FAILED: %d check(s): %s" % (len(fails), fails))
    sys.exit(1)
print("ALL PASS")

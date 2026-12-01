"""Coverage for `log_mistake.py` (B139): one call prepends one MISTAKES.md entry, file never read by the agent.

    python plugins/cairn/tools/test_log_mistake.py

Every case runs under `tempfile.mkdtemp()` with `CLAUDE_CONFIG_DIR` pointed at it, set before the
tool is imported, so the real `~/.claude/logs/MISTAKES.md` is never touched. Sections:

  1. fresh file: created with the header hook's own HEADER, entry after it, fenced example skipped
  2. existing file: new entry above the previous top entry, everything else byte-identical
  3. categories: the file's own names, `user` mapped to a single custom name, a bad --who refused
  4. bad arguments: empty --what, empty --repo, malformed --date; nothing written
  5. CLAUDE_CONFIG_DIR override and a Windows-style path; CRLF and BOM kept
  6. the CLI: prints the heading only, exit 2 with one stderr line on a bad --who
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ["CLAUDE_CONFIG_DIR"] = tempfile.mkdtemp(prefix="logmistake-boot-")
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "hooks"))

import ensure_mistakes_file                                   # noqa: E402
import log_mistake                                            # noqa: E402

fails = []


def check(label, got, want):
    ok = got == want
    print(("  ok   " if ok else "  FAIL ") + label + ("" if ok else f"   got={got!r} want={want!r}"))
    if not ok:
        fails.append(label)


def sandbox(name):
    cfg = Path(tempfile.mkdtemp(prefix="logmistake-%s-" % name))
    os.environ["CLAUDE_CONFIG_DIR"] = str(cfg)
    (cfg / "logs").mkdir()              # B164: the file lives in <config>/logs/
    return cfg


def target(cfg):
    return cfg / "logs" / "MISTAKES.md"


OWN_HEADER = """# Mistakes

A running log. Newest first.

Categories: **agent** (the agent got it wrong), **owner** (a misstep on the
owner's side), **process** (the system failed to prevent it).

---
"""

TOP = "## 2026-11-20 -- alpha -- agent\nOld top entry. **Lesson:** old lesson.\n"
NEXT = "## 2026-11-19 -- beta -- process\nOlder entry.\n"

# --- 1. fresh file ----------------------------------------------------------------------------
print("1. fresh file")
cfg = sandbox("fresh")
heading = log_mistake.log("cairn", "agent", "Did the wrong thing.", "Do the right thing.",
                          date="2026-11-28")
check("returns the heading line", heading, "## 2026-11-28 -- cairn -- agent")
text = target(cfg).read_text(encoding="utf-8")
check("file starts with the header hook's own HEADER", text.startswith(ensure_mistakes_file.HEADER), True)
tail = text[len(ensure_mistakes_file.HEADER):]
check("entry lands after the header, one blank line before, body directly under",
      tail, "\n## 2026-11-28 -- cairn -- agent\nDid the wrong thing. **Lesson:** Do the right thing.\n")
check("the fenced example in the header is not taken for an entry",
      text.index("## 2026-11-28") > text.index("## YYYY-MM-DD"), True)

# a second entry into that fresh file goes ABOVE the first one, not after the header's fence
log_mistake.log("cairn", "process", "Second.", date="2026-11-29")
text = target(cfg).read_text(encoding="utf-8")
check("second entry goes above the first",
      text.index("## 2026-11-29 -- cairn -- process") < text.index("## 2026-11-28 -- cairn -- agent"), True)
check("no Lesson suffix when --lesson is absent", "Second.\n\n## 2026-11-28" in text, True)
check("header still intact", text.startswith(ensure_mistakes_file.HEADER), True)

# empty existing file (not missing): entry only, no header invented
cfg = sandbox("empty")
target(cfg).write_text("", encoding="utf-8")
log_mistake.log("cairn", "agent", "x", date="2026-11-28")
check("empty file gets just the entry", target(cfg).read_text(encoding="utf-8"),
      "## 2026-11-28 -- cairn -- agent\nx\n")

# --- 2. existing file -------------------------------------------------------------------------
print("2. existing file")
cfg = sandbox("existing")
before = OWN_HEADER + "\n" + TOP + "\n" + NEXT
target(cfg).write_text(before, encoding="utf-8")
log_mistake.log("gamma", "agent", "New one.", "New lesson.", date="2026-11-28", machine="m1")
after = target(cfg).read_text(encoding="utf-8")
entry = "## 2026-11-28 -- gamma -- agent\nNew one. **Lesson:** New lesson. (machine: m1)\n"
check("new entry sits directly above the previous top entry",
      after, OWN_HEADER + "\n" + entry + "\n" + TOP + "\n" + NEXT)
check("everything from the old top entry down is byte-identical",
      after.endswith(TOP + "\n" + NEXT), True)

# multi-line --what and --lesson fold to one line
cfg = sandbox("fold")
target(cfg).write_text(OWN_HEADER, encoding="utf-8")
log_mistake.log("r", "agent", "line one\nline two\n\n  three", "a\nb", date="2026-11-28")
after = target(cfg).read_text(encoding="utf-8")
check("newlines in --what/--lesson are folded to spaces",
      "\nline one line two three **Lesson:** a b\n" in after, True)

# a heading-shaped line inside a fence ABOVE the first entry is skipped; tilde fences too
cfg = sandbox("fence")
fenced = "# Mistakes\n\n~~~\n## not an entry\n~~~\n\n" + TOP
target(cfg).write_text(fenced, encoding="utf-8")
log_mistake.log("r", "agent", "x", date="2026-11-28")
after = target(cfg).read_text(encoding="utf-8")
check("tilde-fenced heading skipped, entry above the real top",
      after, "# Mistakes\n\n~~~\n## not an entry\n~~~\n\n## 2026-11-28 -- r -- agent\nx\n\n" + TOP)

# --- 3. categories ----------------------------------------------------------------------------
print("3. categories")
check("declared categories read from the header paragraph, across a wrapped line",
      log_mistake.declared_categories(OWN_HEADER), ["agent", "owner", "process"])
check("the plugin's own header declares agent, user, process",
      log_mistake.declared_categories(ensure_mistakes_file.HEADER), ["agent", "user", "process"])
check("the file's own custom name is accepted", log_mistake.resolve_category("owner", OWN_HEADER), "owner")
check("`user` maps to the single custom name", log_mistake.resolve_category("user", OWN_HEADER), "owner")
check("case-insensitive", log_mistake.resolve_category("Agent", OWN_HEADER), "agent")
check("`user` stays `user` under the plugin header",
      log_mistake.resolve_category("user", ensure_mistakes_file.HEADER), "user")
check("no Categories line: the three base names still work",
      log_mistake.resolve_category("process", "# Mistakes\n"), "process")
try:
    log_mistake.resolve_category("someone", OWN_HEADER)
    check("unknown --who refused", "accepted", "UsageError")
except log_mistake.UsageError as exc:
    check("unknown --who refused, naming the allowed set",
          "agent, owner, process, user" in str(exc), True)
two_custom = "Categories: **agent**, **red**, **blue**, **process**\n"
check("two custom names: `user` is not guessed between them",
      log_mistake.resolve_category("user", two_custom), "user")
check("bold text outside the Categories paragraph is not a category",
      log_mistake.declared_categories("**bold** words\n\nCategories: **agent**\n\n**later**\n"), ["agent"])

cfg = sandbox("custom")
target(cfg).write_text(OWN_HEADER, encoding="utf-8")
h = log_mistake.log("r", "user", "x", date="2026-11-28")
check("written heading uses the file's own name", h, "## 2026-11-28 -- r -- owner")

# --- 4. bad arguments write nothing ------------------------------------------------------------
print("4. bad arguments")
for label, kwargs in (("empty --what", dict(what="   ")),
                      ("empty --repo", dict(repo=" ")),
                      ("malformed --date", dict(date="28-11-2026")),
                      ("bad --who", dict(who="nobody"))):
    cfg = sandbox("bad")
    target(cfg).write_text(OWN_HEADER, encoding="utf-8")
    args = dict(repo="r", who="agent", what="x", lesson="", date="2026-11-28")
    args.update(kwargs)
    try:
        log_mistake.log(**args)
        check(label + " refused", "written", "UsageError")
    except log_mistake.UsageError:
        check(label + " refused", True, True)
    check(label + " leaves the file untouched", target(cfg).read_text(encoding="utf-8"), OWN_HEADER)
cfg = sandbox("bad-missing")
try:
    log_mistake.log("r", "agent", "", date="2026-11-28")
except log_mistake.UsageError:
    pass
check("a refused call does not create a missing file", target(cfg).exists(), False)
cfg = sandbox("date")
check("an unpadded --date is written zero-padded",
      log_mistake.log("r", "agent", "x", date="2026-1-5"), "## 2026-01-05 -- r -- agent")
check("default --date is today",
      log_mistake.log("r", "agent", "y").split(" -- ")[0], "## " + __import__("datetime").date.today().isoformat())

# --- 5. config dir, Windows paths, CRLF, BOM ---------------------------------------------------
print("5. config dir and line endings")
cfg = sandbox("override")
check("target follows CLAUDE_CONFIG_DIR, in logs/ (B164)", log_mistake.target_path(), cfg / "logs" / "MISTAKES.md")
nested = cfg / "not yet" / "made"
os.environ["CLAUDE_CONFIG_DIR"] = str(nested)
log_mistake.log("r", "agent", r"Wrote to D:\data\out.txt by mistake.", date="2026-11-28")
check("missing config dir is created", (nested / "logs" / "MISTAKES.md").exists(), True)
check("a Windows path in --what is kept verbatim",
      r"Wrote to D:\data\out.txt by mistake." in (nested / "logs" / "MISTAKES.md").read_text(encoding="utf-8"), True)
if os.name == "nt":
    os.environ["CLAUDE_CONFIG_DIR"] = str(cfg).replace("\\", "/")
    check("forward-slash Windows config path resolves to the same file",
          log_mistake.target_path().resolve(), (cfg / "logs" / "MISTAKES.md").resolve())

cfg = sandbox("crlf")
crlf = (OWN_HEADER + "\n" + TOP).replace("\n", "\r\n")
target(cfg).write_bytes(("\ufeff" + crlf).encode("utf-8"))
log_mistake.log("r", "agent", "x", date="2026-11-28")
raw = target(cfg).read_bytes().decode("utf-8")
check("BOM kept", raw.startswith("\ufeff"), True)
check("CRLF kept throughout, no bare LF", raw.replace("\r\n", "").count("\n"), 0)
check("CRLF file: entry above the top entry",
      raw, "\ufeff" + (OWN_HEADER + "\n## 2026-11-28 -- r -- agent\nx\n\n" + TOP).replace("\n", "\r\n"))
check("no temp file left behind", sorted(p.name for p in (cfg / "logs").iterdir()), ["MISTAKES.md"])
check("nothing written to the old config-dir path", (cfg / "MISTAKES.md").exists(), False)

# --- 6. the CLI --------------------------------------------------------------------------------
print("6. CLI")
cfg = sandbox("cli")
env = dict(os.environ, CLAUDE_CONFIG_DIR=str(cfg))
tool = str(HERE / "log_mistake.py")
proc = subprocess.run([sys.executable, tool, "--repo", "r", "--who", "agent", "--what", "x y",
                       "--lesson", "z", "--date", "2026-11-28"],
                      capture_output=True, text=True, encoding="utf-8", env=env,
                      stdin=subprocess.DEVNULL, timeout=60)
check("CLI exit 0", proc.returncode, 0)
check("CLI prints the heading line and nothing else", proc.stdout, "## 2026-11-28 -- r -- agent\n")
check("CLI wrote the file", target(cfg).exists(), True)
proc = subprocess.run([sys.executable, tool, "--repo", "r", "--who", "nobody", "--what", "x"],
                      capture_output=True, text=True, encoding="utf-8", env=env,
                      stdin=subprocess.DEVNULL, timeout=60)
check("CLI bad --who exits 2", proc.returncode, 2)
check("CLI bad --who: one stderr line, nothing on stdout",
      (proc.stdout, len(proc.stderr.strip().splitlines())), ("", 1))
check("CLI bad --who wrote nothing new", target(cfg).read_text(encoding="utf-8").count("## 2026"), 1)

print()
if fails:
    print("FAILED: %s" % fails)
    sys.exit(1)
print("ALL PASS")

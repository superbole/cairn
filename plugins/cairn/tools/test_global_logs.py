"""Coverage for `hooks/global_logs.py` (B164): the move of MISTAKES.md and CREDENTIALS.md from
`<config>/` to `<config>/logs/`, the pointer stub left behind, and entries written to the stub by an
older plugin. Every case runs in a temp `CLAUDE_CONFIG_DIR`, so the real `~/.claude` is never read
or written.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ["CLAUDE_CONFIG_DIR"] = tempfile.mkdtemp(prefix="globallogs-boot-")
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "hooks"))

import ensure_credentials_file                                # noqa: E402
import ensure_mistakes_file                                   # noqa: E402
import global_logs as gl                                      # noqa: E402
import log_mistake                                            # noqa: E402

fails = []


def check(label, got, want):
    ok = got == want
    print(("  ok   " if ok else "  FAIL ") + label + ("" if ok else f"   got={got!r} want={want!r}"))
    if not ok:
        fails.append(label)


def sandbox(name):
    cfg = Path(tempfile.mkdtemp(prefix="globallogs-%s-" % name))
    os.environ["CLAUDE_CONFIG_DIR"] = str(cfg)
    return cfg


def read(p):
    return p.read_text(encoding="utf-8")


ENTRY_OLD = "## 2026-11-20 -- r -- agent\nold entry\n"
REAL = ensure_mistakes_file.HEADER + "\n" + ENTRY_OLD

print("1. paths")
cfg = sandbox("paths")
check("logs dir follows CLAUDE_CONFIG_DIR", gl.logs_dir(), cfg / "logs")
check("mistakes path", gl.mistakes_path(), cfg / "logs" / "MISTAKES.md")
check("credentials path", gl.credentials_path(), cfg / "logs" / "CREDENTIALS.md")
check("log_mistake writes the same path", log_mistake.target_path(), gl.mistakes_path())

print("2. fresh machine: nothing to move, files created in logs/")
cfg = sandbox("fresh")
line = ensure_mistakes_file.ensure()
check("mistakes created in logs/", (cfg / "logs" / "MISTAKES.md").exists(), True)
check("one line says created", "Created" in (line or ""), True)
check("no old-path file appears", (cfg / "MISTAKES.md").exists(), False)
ensure_credentials_file.ensure()
check("credentials created in logs/", (cfg / "logs" / "CREDENTIALS.md").exists(), True)
check("second run is silent", ensure_mistakes_file.ensure(), None)

print("3. an existing machine: moved once, stub left, content and mtime kept")
cfg = sandbox("move")
(cfg / "MISTAKES.md").write_text(REAL, encoding="utf-8")
(cfg / "CREDENTIALS.md").write_text("# Credentials\n\n| name | where |\n", encoding="utf-8")
old_mtime = 1_700_000_000
os.utime(cfg / "MISTAKES.md", (old_mtime, old_mtime))
line = ensure_mistakes_file.ensure()
check("content moved byte for byte", read(cfg / "logs" / "MISTAKES.md"), REAL)
check("mtime carried over (a move is not an append)",
      int((cfg / "logs" / "MISTAKES.md").stat().st_mtime), old_mtime)
check("old path is a stub", gl.is_stub(read(cfg / "MISTAKES.md")), True)
check("stub names the new path", str(cfg / "logs" / "MISTAKES.md") in read(cfg / "MISTAKES.md"), True)
check("report says moved", (line or "").startswith("[to the agent] Moved"), True)
ensure_credentials_file.ensure()
check("credentials moved", read(cfg / "logs" / "CREDENTIALS.md"), "# Credentials\n\n| name | where |\n")
check("credentials stub", gl.is_stub(read(cfg / "CREDENTIALS.md")), True)
check("next run is silent", ensure_mistakes_file.ensure(), None)
check("...and changes nothing", read(cfg / "logs" / "MISTAKES.md"), REAL)

print("4. an older plugin writes to the stub: the entry is moved in at the next start")
os.environ["CLAUDE_CONFIG_DIR"] = str(cfg)
# what v1.80.0's log_mistake.py does: prepend to <config>/MISTAKES.md, which is now the stub
log_mistake.log("r", "agent", "written by the old plugin", date="2026-12-01",
                path=cfg / "MISTAKES.md")
check("control: the stray landed in the stub",
      gl.strays(read(cfg / "MISTAKES.md")) != "", True)
line = ensure_mistakes_file.ensure()
moved = read(cfg / "logs" / "MISTAKES.md")
check("stray is now in the real file", "written by the old plugin" in moved, True)
check("...above the older entry (newest first)",
      moved.index("written by the old plugin") < moved.index("old entry"), True)
check("...and below the header", moved.index("# Mistakes") < moved.index("written by"), True)
check("stub reset to empty", gl.strays(read(cfg / "MISTAKES.md")), "")
check("report names the old writer", "still writes the old path" in (line or ""), True)

print("5. never overwrite: both files hold different content")
cfg = sandbox("both")
(cfg / "logs").mkdir()
(cfg / "MISTAKES.md").write_text(REAL, encoding="utf-8")
(cfg / "logs" / "MISTAKES.md").write_text(REAL + "## 2026-11-30 -- r -- agent\nnewer\n", encoding="utf-8")
line = gl.migrate("MISTAKES.md")
check("old untouched", read(cfg / "MISTAKES.md"), REAL)
check("new untouched", "newer" in read(cfg / "logs" / "MISTAKES.md"), True)
check("report says both hold content", "Both" in (line or ""), True)
check("report names the fix", "--stub MISTAKES.md" in (line or ""), True)
check("same conflict is reported again next time", gl.migrate("MISTAKES.md") == line, True)

print("6. both present and identical: the old one becomes a stub")
cfg = sandbox("same")
(cfg / "logs").mkdir()
(cfg / "MISTAKES.md").write_text(REAL, encoding="utf-8")
(cfg / "logs" / "MISTAKES.md").write_text(REAL, encoding="utf-8")
check("silent", gl.migrate("MISTAKES.md"), None)
check("old is a stub", gl.is_stub(read(cfg / "MISTAKES.md")), True)

print("7. CRLF and BOM in the old file")
cfg = sandbox("crlf")
raw = ("﻿" + REAL.replace("\n", "\r\n")).encode("utf-8")
(cfg / "MISTAKES.md").write_bytes(raw)
gl.migrate("MISTAKES.md")
check("moved byte for byte", (cfg / "logs" / "MISTAKES.md").read_bytes(), raw)
check("stub keeps CRLF", b"\r\n" in (cfg / "MISTAKES.md").read_bytes(), True)
check("a CRLF stub is still a stub", gl.is_stub(gl._norm((cfg / "MISTAKES.md").read_bytes())), True)

print("8. a stray for credentials is appended, not prepended")
cfg = sandbox("credstray")
(cfg / "CREDENTIALS.md").write_text("# Credentials\n\nrow a\n", encoding="utf-8")
gl.migrate("CREDENTIALS.md")
with open(cfg / "CREDENTIALS.md", "a", encoding="utf-8") as fh:
    fh.write("\nrow b, added by an older session\n")
gl.migrate("CREDENTIALS.md")
text = read(cfg / "logs" / "CREDENTIALS.md")
check("row a kept first", text.index("row a") < text.index("row b"), True)
check("row b marked as moved", "moved here from the old path" in text, True)

print("9. the CLI")
cfg = sandbox("cli")
(cfg / "MISTAKES.md").write_text(REAL, encoding="utf-8")
env = dict(os.environ, CLAUDE_CONFIG_DIR=str(cfg))
out = subprocess.run([sys.executable, str(HERE.parent / "hooks" / "global_logs.py"), "--migrate"],
                     capture_output=True, text=True, env=env)
check("--migrate exits 0", out.returncode, 0)
check("--migrate reports the move", "Moved" in out.stdout, True)
check("--migrate reports nothing for credentials", "CREDENTIALS.md: nothing to move" in out.stdout, True)
bad = subprocess.run([sys.executable, str(HERE.parent / "hooks" / "global_logs.py"), "--stub", "x.md"],
                     capture_output=True, text=True, env=env)
check("--stub refuses an unknown name", bad.returncode, 2)

print()
if fails:
    print("FAILED: %d" % len(fails))
    for f in fails:
        print("  - " + f)
    sys.exit(1)
print("ALL PASS")

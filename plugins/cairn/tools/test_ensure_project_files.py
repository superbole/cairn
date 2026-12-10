"""Coverage for `ensure_project_files.py` (B35) and the `"empty"` CHANGELOG reason it relies on.

    python plugins/cairn/tools/test_ensure_project_files.py

Fixtures only: temp directories and throwaway git repos, with `CLAUDE_CONFIG_DIR` pointed at a
temp dir before anything is imported, so the issues-cache lookup never touches the real
`~/.claude/`. Needs `git` on PATH. The receipt half of B35 is in `test_wrap_receipt.py`.
"""
import io
import json
import os
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parent
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "tools"))
os.environ["CLAUDE_CONFIG_DIR"] = tempfile.mkdtemp(prefix="cairn-cfg-")
NW = {"creationflags": 0x08000000} if os.name == "nt" else {}

import backlog_file                                          # noqa: E402
import ensure_project_files as epf                           # noqa: E402
import session_orientation                                   # noqa: E402

fails = []
SET = ["INBOX.md", "BACKLOG.md", "CHANGELOG.md", "docs/decisions.md"]


def check(label, got, want=True):
    ok = got == want
    print(("  ok   " if ok else "  FAIL ") + label + ("" if ok else f"   got={got!r} want={want!r}"))
    if not ok:
        fails.append(label)


def repo(next_md=True, git=True):
    root = Path(tempfile.mkdtemp(prefix="cairn-epf-"))
    if git:
        subprocess.run(["git", "init", "-q", str(root)], capture_output=True, timeout=30, **NW)
    if next_md:
        (root / "NEXT.md").write_text("# NEXT\n\n## Queue\n", encoding="utf-8")
    return root


def cli(root, *args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = epf.main(["--root", str(root), *args])
    return code, buf.getvalue()


print("\n1. No NEXT.md: refuses, creates nothing, even with --create")
r = repo(next_md=False)
code, out = cli(r, "--create")
check("exit 0", code, 0)
check("says it is not a member", "not a member project" in out)
check("nothing written", sorted(p.name for p in r.iterdir() if p.name != ".git"), [])

print("\n2. NEXT.md only, report mode: four missing lines, nothing written")
r = repo()
code, out = cli(r)
check("exit 0", code, 0)
check("four missing lines", sum(1 for ln in out.splitlines() if ln.strip().startswith("missing")), 4)
check("nothing written", [n for n in SET if (r / n).exists()], [])
check("the BACKLOG line warns about the import (D61)", "import any open issues" in out)

print("\n3. --create writes the set; a second run creates nothing and reports present")
code, out = cli(r, "--create")
check("exit 0", code, 0)
check("all four exist", [n for n in SET if (r / n).is_file()], SET)
check("git add line names exactly the created paths (9)",
      out.strip().splitlines()[-1], "Stage them with: git add " + " ".join(SET))
check("LF line endings, no BOM", all(b"\r\n" not in (r / n).read_bytes()
                                     and not (r / n).read_bytes().startswith(b"\xef\xbb\xbf")
                                     for n in SET))
code, out2 = cli(r, "--create")
check("second --create writes nothing", "  created " not in out2 and "Nothing created." in out2)
code, out3 = cli(r)
check("report then says complete", "The set is complete." in out3)

print("\n4. An existing INBOX.md is byte-identical after --create; an empty one counts as present")
r = repo()
(r / "INBOX.md").write_bytes(b"# mine\r\n- a real bullet\r\n")
(r / "CHANGELOG.md").write_bytes(b"")
cli(r, "--create")
check("INBOX untouched", (r / "INBOX.md").read_bytes(), b"# mine\r\n- a real bullet\r\n")
check("empty CHANGELOG untouched", (r / "CHANGELOG.md").read_bytes(), b"")

print("\n5-7. Blank means blank")
r = repo()
cli(r, "--create")
shown, total, unclosed = session_orientation._inbox_items(r)
check("INBOX: zero items", total, 0)
check("INBOX: no unclosed fence", unclosed, None)
check("BACKLOG: parses to no items", backlog_file.parse(r), [])
check("BACKLOG: session start is silent", backlog_file.summary_lines(r), [])
check("BACKLOG: no stranded headings, so a sync is not refused", backlog_file.unparsed_headings(r), [])
check("CHANGELOG: reason is empty", backlog_file._changelog_unreadable_reason(r), "empty")
(r / "CHANGELOG.md").write_text("# CHANGELOG\n\n## Unreleased\n\nstuff\n", encoding="utf-8")
check("a real non-date heading is still unparseable",
      backlog_file._changelog_unreadable_reason(r), "unparseable")
(r / "CHANGELOG.md").write_text("# C\n\n```\n## 2026-01-01\n```\n", encoding="utf-8")
check("a fenced dated heading only is empty, not dated", backlog_file._changelog_unreadable_reason(r), "empty")
(r / "CHANGELOG.md").write_text("# C\n\n## 2026-01-01 — x\n", encoding="utf-8")
check("a dated entry is readable", backlog_file._changelog_unreadable_reason(r), None)
(r / "CHANGELOG.md").unlink()
check("no file is still missing", backlog_file._changelog_unreadable_reason(r), "missing")

print("\n8. Rationale record: a known name is reported and nothing is created")
for setup, want in ((lambda r: ((r / "docs" / "adr").mkdir(parents=True),
                                (r / "docs" / "adr" / "0001-x.md").write_text("x\n")), "docs/adr/"),
                    (lambda r: (r / "DECISIONS.md").write_text("x\n"), "DECISIONS.md")):
    r = repo()
    setup(r)
    check(f"{want}: reported as the record", f"present   {want}" in cli(r)[1])
    cli(r, "--create")
    check(f"{want}: docs/decisions.md not created", (r / "docs" / "decisions.md").exists(), False)
r = repo()
inc = r / "plugins" / "x" / "skills" / "wrap" / "references"
inc.mkdir(parents=True)
(inc / "incidents.md").write_text("x\n", encoding="utf-8")
subprocess.run(["git", "-C", str(r), "add", "plugins"], capture_output=True, timeout=30, **NW)
check("a tracked **/references/incidents.md counts",
      epf.rationale_record(r), "plugins/x/skills/wrap/references/incidents.md")
r = repo()
(r / "docs" / "adr").mkdir(parents=True)
check("an empty docs/adr/ does not count", epf.rationale_record(r), None)
(r / "examples").mkdir()
(r / "examples" / "decisions.md").write_text("x\n", encoding="utf-8")
check("an off-list copy does not count (no tree search)", epf.rationale_record(r), None)

print("\n10. A root inside a subdirectory resolves to the toplevel")
r = repo()
(r / "sub" / "deeper").mkdir(parents=True)
check("toplevel", epf.resolve_root(str(r / "sub" / "deeper")).resolve(), r.resolve())

print("\n11. One file failing does not stop the others")
r = repo()
(r / "docs").write_text("a file where a directory should be\n", encoding="utf-8")
code, out = cli(r, "--create")
check("exit 0", code, 0)
check("the failure is named", "FAILED    docs/decisions.md" in out)
check("the others were written", [n for n in SET[:3] if (r / n).is_file()], SET[:3])
check("the git add line omits the failure", "decisions" not in out.strip().splitlines()[-1])

print("\n12. D61: a cached issue listing gives the count")
r = repo()
import issues_backlog                                        # noqa: E402
cache = issues_backlog._paths(r)[0]
cache.write_text(json.dumps({"repo": "o/n", "issues": [{"number": 1}, {"number": 2}]}),
                 encoding="utf-8")
code, out = cli(r)
check("count and repo named", "import its 2 open issue(s) from o/n" in out)

print("\n%s" % ("ALL PASS" if not fails else "FAILED: %s" % fails))
sys.exit(1 if fails else 0)

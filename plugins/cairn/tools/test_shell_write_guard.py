"""Every write shape `shell_write_guard.py` asks on, and the reads it must leave alone (B138).

    python plugins/cairn/tools/test_shell_write_guard.py [<plugin root>]

Drives the hook as a subprocess with real PreToolUse payloads. Everything lives in one throwaway
directory, deleted on exit: the project, a sibling "repo" outside it, an added directory, a
scratchpad, a temp dir, a home and a CLAUDE_CONFIG_DIR whose settings.json turns the write block
on. HOME, USERPROFILE and TEMP point into it, so `~` and the temp exemption are tested against
paths this test owns, never the real ones.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1
            else Path(__file__).resolve().parent.parent).resolve()
HOOK = ROOT / "hooks" / "shell_write_guard.py"
NW = {"creationflags": 0x08000000} if os.name == "nt" else {}
NT = os.name == "nt"
fails = []


def check(name, got, want):
    ok = got == want
    print(("  ok   " if ok else "  FAIL ") + name + ("" if ok else f"   got={got!r} want={want!r}"))
    if not ok:
        fails.append(name)


# Not under /tmp off Windows: the hook exempts /tmp and /var/tmp outright, so a sibling "repo"
# there reads as inside and every [outside, asks] case went silent on Linux CI.
with tempfile.TemporaryDirectory(prefix="shell-guard-", ignore_cleanup_errors=True,
                                 dir=None if NT else Path.home()) as tmp:
    base = Path(tmp).resolve()
    proj, sib, added, scratch, temp, home = (base / n for n in
                                             ("proj", "sib", "added", "scratch", "t", "home"))
    for d in (proj / ".claude", sib, added, scratch, temp, home / ".claude"):
        d.mkdir(parents=True)
    cfg = home / ".claude"

    def settings(block=True):
        (cfg / "settings.json").write_text(json.dumps(
            {"blockWritesOutsideWorkingDirectories": block}), "utf-8")
    settings()
    (proj / ".claude" / "settings.json").write_text(json.dumps(
        {"permissions": {"additionalDirectories": [added.as_posix()]}}), "utf-8")

    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR",)}
    env.update(CLAUDE_CONFIG_DIR=str(cfg), HOME=str(home), USERPROFILE=str(home),
               TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp), CLAUDE_PROJECT_DIR=str(proj))

    def run(command, tool="Bash", cwd=proj, extra=None, args=()):
        payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(cwd),
                   "tool_input": {"command": command}, "scratchpad_dir": str(scratch)}
        payload.update(extra or {})
        p = subprocess.run((sys.executable, str(HOOK), *args), input=json.dumps(payload),
                           cwd=cwd, capture_output=True, text=True, env=env, **NW)
        return p

    def decision(command, tool="Bash", **kw):
        p = run(command, tool, **kw)
        if p.returncode != 0 or p.stderr.strip():
            return f"exit {p.returncode}: {p.stderr.strip()[:200]}"
        if not p.stdout.strip():
            return None
        return json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"]

    def both(label, template, tool="Bash"):
        """`template` with {t} as an inside target, then as an outside one."""
        check(f"{label}  [inside, silent]", decision(template.format(t=P), tool), None)
        check(f"{label}  [outside, asks]", decision(template.format(t=O), tool), "ask")

    P, O = proj.as_posix(), sib.as_posix()

    print("\n1. bash write shapes, inside vs outside")
    for label, t in [
        ("redirect >", "echo x > {t}/x.txt"), ("redirect >>", "echo x >> {t}/x.txt"),
        ("redirect 2>", "ls nope 2> {t}/err.txt"), ("redirect &>", "ls &> {t}/all.txt"),
        ("redirect >|", "echo x >| {t}/x.txt"), ("no space >", "echo x >{t}/x.txt"),
        ("tee", "echo x | tee {t}/x.txt"), ("tee -a", "echo x | tee -a {t}/x.txt"),
        ("dd of=", "dd if=a.bin of={t}/b.bin"), ("cp", "cp a.txt {t}/"),
        ("cp -t", "cp -t {t} a.txt"), ("mv", "mv a.txt {t}/b.txt"), ("rm", "rm -f {t}/x.txt"),
        ("rmdir", "rmdir {t}/d"), ("mkdir -p", "mkdir -p {t}/d/e"), ("touch", "touch {t}/x"),
        ("ln -s", "ln -s a.txt {t}/link"), ("install", "install -m 644 a.txt {t}/a.txt"),
        ("chmod", "chmod +x {t}/run.sh"), ("truncate", "truncate -s 0 {t}/x.txt"),
        ("sed -i", "sed -i 's/a/b/' {t}/x.txt"), ("sed -i -e", "sed -i.bak -e 's/a/b/' {t}/x"),
        ("perl -pi -e", "perl -pi -e 's/a/b/' {t}/x.txt"), ("rsync", "rsync -a src/ {t}/dst/"),
        ("robocopy", "robocopy src {t}/dst /MIR"),
        ("python -c open w", "python -c \"open('{t}/x.txt', 'w').write('x')\""),
        ("python heredoc write_text",
         "python - <<'EOF'\nfrom pathlib import Path\nPath('{t}/x.txt').write_text('x')\nEOF"),
        ("node writeFileSync", "node -e \"require('fs').writeFileSync('{t}/x', 'y')\""),
        ("in an if/then", "if true; then cp a.txt {t}/; fi"),
        ("after sudo", "sudo touch {t}/x"),
        ("quoted target", "echo x > \"{t}/a b.txt\""),
        ("line continuation", "cp a.txt \\\n  {t}/b.txt"),
    ]:
        both(label, t)

    print("\n2. git write verbs in another repo")
    for label, t in [
        ("git -C commit", "git -C {t} commit -m x"), ("git -C add", "git -C {t} add a.txt"),
        ("git -C checkout", "git -C {t} checkout main"), ("git -C reset", "git -C {t} reset HEAD"),
        ("git -C push", "git -C {t} push"), ("git -C fetch", "git -C {t} fetch origin"),
        ("git -C pull", "git -C {t} pull"), ("git -C stash", "git -C {t} stash"),
        ("git -C branch -D", "git -C {t} branch -D old"), ("git -C tag", "git -C {t} tag v1"),
        ("git --git-dir=", "git --git-dir={t}/.git fetch"),
        ("git --work-tree", "git --work-tree {t} checkout ."),
        ("cd && git commit", "cd {t} && git commit -m x"),
        ("cd ; git add", "cd \"{t}\"; git add -A"),
        ("cd && relative redirect", "cd {t} && echo x > rel.txt"),
    ]:
        both(label, t)
    for label, cmd in [
        ("git -C status", f"git -C {O} status"), ("git -C log", f"git -C {O} log --oneline -5"),
        ("git -C diff", f"git -C {O} diff"), ("git -C branch (list)", f"git -C {O} branch"),
        ("git -C stash list", f"git -C {O} stash list"), ("git -C tag -l", f"git -C {O} tag -l"),
        ("cd && git status", f"cd {O} && git status"),
        ("git commit here", "git commit -m 'x > y'"),
    ]:
        check(f"{label}  [read, silent]", decision(cmd), None)

    print("\n3. PowerShell shapes")
    PW, OW = str(proj), str(sib)                             # native separators
    for label, t in [
        ("Out-File", "'x' | Out-File {t}\\x.txt"), ("Out-File -FilePath", "'x' | Out-File -FilePath '{t}\\x.txt' -Encoding utf8"),
        ("Set-Content", "Set-Content -Path {t}\\x.txt -Value 'C:\\elsewhere'"),
        ("Set-Content positional", "Set-Content {t}\\x.txt 'hi'"),
        ("Add-Content", "Add-Content {t}\\x.txt 'hi'"), ("sc", "sc {t}\\x.txt 'hi'"),
        ("ac", "ac {t}\\x.txt 'hi'"), ("Copy-Item", "Copy-Item a.txt -Destination {t}\\a.txt"),
        ("Copy-Item positional", "Copy-Item a.txt {t}\\a.txt"), ("copy", "copy a.txt {t}"),
        ("cp", "cp a.txt {t}"), ("Move-Item", "Move-Item {t}\\a.txt b.txt"),
        ("move", "move a.txt {t}"), ("mv", "mv a.txt {t}"),
        ("Remove-Item", "Remove-Item -Recurse -Force {t}\\d"), ("rm", "rm {t}\\x.txt"),
        ("del", "del {t}\\x.txt"), ("ri", "ri {t}\\x.txt"),
        ("New-Item", "New-Item -ItemType Directory -Force -Path {t}\\d"),
        ("ni", "ni {t}\\x.txt"), ("Rename-Item", "Rename-Item {t}\\a.txt -NewName b.txt"),
        ("Clear-Content", "Clear-Content {t}\\x.txt"),
        ("Tee-Object", "Get-Date | Tee-Object -FilePath {t}\\x.txt"),
        ("redirect >", "Get-Date > {t}\\x.txt"), ("redirect >>", "Get-Date >> '{t}\\x.txt'"),
        ("[IO.File]::WriteAllText", "[IO.File]::WriteAllText('{t}\\x.txt', 'hi')"),
        ("here-string then write", "$s = @'\nnot > {t}\\fake\n'@\nSet-Content {t}\\x.txt $s"),
    ]:
        # Off Windows `proj\x.txt` is one filename beside proj, so it asks (safely, but wrongly
        # for this case): give pwsh on Linux the separator its users type.
        sep = (lambda c: c) if NT else (lambda c: c.replace("\\", "/"))
        check(f"PS {label}  [inside, silent]", decision(sep(t.format(t=PW)), "PowerShell"), None)
        check(f"PS {label}  [outside, asks]", decision(sep(t.format(t=OW)), "PowerShell"), "ask")

    print("\n4. reads and hidden targets stay silent")
    for label, cmd, tool in [
        ("sed -n", f"sed -n 1,80p {O}/x.txt", "Bash"),
        ("awk | sort", f"awk '{{print $1}}' {O}/x.txt | sort | uniq -c", "Bash"),
        ("head of outside", f"head -30 {O}/x.txt", "Bash"),
        ("outside read, inside redirect", f"grep a {O}/x.txt > out.txt", "Bash"),
        ("cp FROM outside", f"cp {O}/x.txt ./", "Bash"),
        ("python heredoc read", f"python - <<'EOF'\nprint(open('{O}/x.txt').read())\nEOF", "Bash"),
        ("heredoc body is not a command", f"cat > notes.txt <<'EOF'\nrm -rf {O}\nEOF", "Bash"),
        ("a .ps1 script", f"powershell -File {OW}\\run.ps1", "PowerShell"),
        ("$env: path read", "Get-Content \"$env:USERPROFILE\\.claude\\x.md\" | Select-String a",
         "PowerShell"),
        ("$env: path read, bash", "cat \"$HOME/.claude/x.md\" | wc -l", "Bash"),
        ("variable target", "cp a.txt $dest", "Bash"),
        ("quoted variable target", "echo x > \"$out/x.txt\"", "Bash"),
        ("substitution target", "rm -rf $(mktemp -d)", "Bash"),
        ("xargs hides the target", f"ls {O} | xargs rm", "Bash"),
        ("path only inside a string", f"echo \"> {O}/x\"", "Bash"),
        ("2>&1 and >&2", "ls 2>&1 | head; echo err >&2", "Bash"),
        ("/dev/null", "ls > /dev/null 2>&1", "Bash"),
        ("NUL", "dir > NUL", "Bash"),
        ("PS $null", f"Get-ChildItem {OW} 2>$null | Out-Null", "PowerShell"),
        ("log_mistake.py (B139)", f"python3 {O}/tools/log_mistake.py --repo cairn --who agent "
                                  "--what \"a > b\" --lesson \"c\"", "Bash"),
        ("unbalanced quote fails open", f"echo \"oops > {O}/x.txt", "Bash"),
        ("git log HEAD~1", "git log HEAD~1..HEAD > ../proj/log.txt", "Bash"),
    ]:
        check(f"{label}  [silent]", decision(cmd, tool), None)

    print("\n5. roots, exemptions, path forms")
    check("additionalDirectories is inside", decision(f"echo x > {added.as_posix()}/x"), None)
    check("scratchpad is inside", decision(f"echo x > {scratch.as_posix()}/x"), None)
    check("temp dir is inside", decision(f"echo x > {temp.as_posix()}/x"), None)
    check("/tmp is exempt", decision("echo x > /tmp/x.txt"), None)
    check("~/.claude/logs/MISTAKES.md is exempt", decision("echo x >> ~/.claude/logs/MISTAKES.md"),
          None)
    check("~/.claude/logs/CREDENTIALS.md is exempt",
          decision("echo x >> ~/.claude/logs/CREDENTIALS.md"), None)
    check("logs/ MISTAKES.md.tmp prepend-and-move is exempt",
          decision("cat - ~/.claude/logs/MISTAKES.md > ~/.claude/logs/MISTAKES.md.tmp && "
                   "mv ~/.claude/logs/MISTAKES.md.tmp ~/.claude/logs/MISTAKES.md"), None)
    check("making the logs/ folder itself is exempt", decision("mkdir -p ~/.claude/logs"), None)
    check("the old ~/.claude/MISTAKES.md (a pointer stub since B164) asks",
          decision("echo x >> ~/.claude/MISTAKES.md"), "ask")
    check("the old ~/.claude/CREDENTIALS.md asks", decision("echo x >> ~/.claude/CREDENTIALS.md"),
          "ask")
    check("a sibling named like logs/ is not exempt", decision("echo x >> ~/.claude/logs2/x.md"),
          "ask")
    check("Claude Code's auto-memory folder is exempt",
          decision("echo '- x' >> ~/.claude/projects/C--proj/memory/MEMORY.md"), None)
    check("...but another file there asks", decision("echo x >> ~/.claude/other.md"), "ask")
    check("...and so does another projects/ file",
          decision("echo x >> ~/.claude/projects/C--proj/session.jsonl"), "ask")
    check("~ outside asks", decision("echo x > ~/x.txt"), "ask")
    check("$HOME outside asks", decision("echo x > $HOME/x.txt"), "ask")
    check("PS $env:USERPROFILE outside asks",
          decision("Set-Content $env:USERPROFILE\\x.txt 'hi'", "PowerShell"), "ask")
    check("../sibling asks", decision("echo x > ../sib/x.txt"), "ask")
    check("../proj/ (back inside) is silent", decision("echo x > ../proj/x.txt"), None)
    check("the project root itself is inside", decision(f"touch {P}"), None)
    check("a name that only STARTS like the project asks",
          decision(f"touch {P}-other/x"), "ask")
    if NT:
        drive, rest = O[0].lower(), O[2:]
        check("/c/... Git Bash form asks", decision(f"echo x > /{drive}{rest}/x.txt"), "ask")
        check("/mnt/c/... WSL form asks", decision(f"wsl cp a /mnt/{drive}{rest}/x"), "ask")
        check("wsl sh -c with a redirect asks",
              decision(f"wsl sh -c \"echo x > /mnt/{drive}{rest}/x\""), "ask")
        check("C:\\ quoted in bash asks", decision(f"echo x > '{OW}\\x.txt'"), "ask")
        check("case-insensitive: inside in UPPER case is silent",
              decision(f"echo x > {P.upper()}/x.txt"), None)
        pd, prest = P[0].lower(), P[2:]
        check("/c/... form of the project is silent", decision(f"touch /{pd}{prest}/x"), None)
        check("additionalDirectories as //c/ rule form", (
            (proj / ".claude" / "settings.local.json").write_text(json.dumps(
                {"permissions": {"additionalDirectories": [f"//{drive}{rest}"]}}), "utf-8"),
            decision(f"echo x > {O}/x.txt"),
            (proj / ".claude" / "settings.local.json").unlink())[1], None)
    import time
    t0 = time.monotonic()
    got = decision("echo x > //unreachable.example.invalid/share/x.txt")
    check("a UNC target asks without a network lookup (under 5 s)",
          (got, time.monotonic() - t0 < 5), ("ask", True))
    check("hook cwd is a root even when it differs from the project",
          decision(f"echo x > {O}/x.txt", cwd=sib), None)

    print("\n6. the gate, the output, Cursor")
    settings(block=False)
    check("write block OFF: silent", decision(f"echo x > {O}/x.txt"), None)
    (cfg / "settings.json").write_text(json.dumps(
        {"permissions": {"blockWritesOutsideWorkingDirectories": True}}), "utf-8")
    check("flag under permissions also counts", decision(f"echo x > {O}/x.txt"), "ask")
    settings()
    p = run(f"echo x > {O}/x.txt")
    out = json.loads(p.stdout)["hookSpecificOutput"]
    check("exit 0", p.returncode, 0)
    check("hookEventName", out["hookEventName"], "PreToolUse")
    check("no transcript (unknown): ask, not deny", out["permissionDecision"], "ask")
    check("reason names verb and target in one line",
          ("`>`" in out["permissionDecisionReason"] and f"{O}/x.txt" in
           out["permissionDecisionReason"] and "\n" not in out["permissionDecisionReason"]),
          True)
    check("other tools are ignored", decision(f"echo x > {O}/x", tool="Read"), None)
    p = subprocess.run((sys.executable, str(HOOK)), input="not json", capture_output=True,
                       text=True, env=env, **NW)
    check("bad stdin: exit 0, no output", (p.returncode, p.stdout), (0, ""))
    cur = {"hook_event_name": "beforeShellExecution", "command": f"echo x > {O}/x.txt",
           "cursor_version": "1.7", "cwd": "", "workspace_roots": [str(proj)]}
    p = subprocess.run((sys.executable, str(HOOK), "--harness", "cursor"), input=json.dumps(cur),
                       capture_output=True, text=True, env=env, **NW)
    check("Cursor: permission ask", p.stdout and json.loads(p.stdout).get("permission"), "ask")
    cur["command"] = f"echo x > {P}/x.txt"
    p = subprocess.run((sys.executable, str(HOOK), "--harness", "cursor"), input=json.dumps(cur),
                       capture_output=True, text=True, env=env, **NW)
    check("Cursor: inside a workspace root is silent", p.stdout, "")

    print("\n7. attended asks, unattended denies, unknown asks (D68, B163)")
    sys.path.insert(0, str(ROOT / "hooks"))
    import attendance
    tx = base / "transcripts"
    tx.mkdir()
    SCHED = {"kind": "task-notification", "subkind": "scheduled-trigger", "fireReason": "scheduled"}

    def user(text, origin=None, **kw):
        d = {"type": "user", "isSidechain": False, "message": {"role": "user", "content": text}}
        if origin:
            d["origin"] = origin
        d.update(kw)
        return d

    tool_result = {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "x", "content": "ok"}]}}
    assistant = {"type": "assistant", "message": {"role": "assistant", "content": "working"}}

    def transcript(name, *entries, raw=None):
        p = tx / f"{name}.jsonl"
        p.write_text(raw if raw is not None else
                     "".join(json.dumps(e, separators=(",", ":")) + "\n" for e in entries), "utf-8")
        return p

    fixtures = {
        "scheduled": transcript("scheduled", {"type": "queue-operation"},
                                user('<scheduled-task name="cairn-afk-sun">go</scheduled-task>', SCHED),
                                assistant, tool_result,
                                user("[Request interrupted by user for tool use]")),
        "scheduled, he answered": transcript("answered", user("<scheduled-task>", SCHED),
                                             assistant, user("Yes, archive", {"kind": "human"})),
        "human first": transcript("human", user("do 1", {"kind": "human"}), assistant,
                                  user("<scheduled-task>", SCHED)),
        "no origin (older)": transcript("old", user("hello"), assistant),
        "empty file": transcript("empty", raw=""),
        "garbage": transcript("garbage", raw="not json\n{\"type\":\"user\",\n"),
        "only meta tool results": transcript("results", tool_result, assistant),
    }
    want = {"scheduled": "unattended", "scheduled, he answered": "attended",
            "human first": "attended", "no origin (older)": "attended", "empty file": "unknown",
            "garbage": "unknown", "only meta tool results": "unknown"}
    for label, path in fixtures.items():
        check(f"classify: {label} -> {want[label]}",
              attendance.classify({"transcript_path": str(path)}), want[label])
    check("classify: missing file -> unknown",
          attendance.classify({"transcript_path": str(tx / "nope.jsonl")}), "unknown")
    check("classify: no transcript_path -> unknown", attendance.classify({}), "unknown")
    check("classify: not a dict -> unknown", attendance.classify(["x"]), "unknown")
    # A subagent's tool call: its own transcript starts with the agent brief, so the parent's wins.
    sid = "11111111-2222-3333-4444-555555555555"
    (tx / f"{sid}.jsonl").write_text(fixtures["scheduled"].read_text("utf-8"), "utf-8")
    sub = tx / sid / "subagents"
    sub.mkdir(parents=True)
    (sub / "agent-abc.jsonl").write_text(json.dumps(user("Search for X")) + "\n", "utf-8")
    check("classify: subagent transcript resolves to the scheduled parent",
          attendance.classify({"transcript_path": str(sub / "agent-abc.jsonl"),
                               "session_id": sid}), "unattended")
    check("classify: subagent with no parent file falls back to its own transcript",
          attendance.classify({"transcript_path": str(sub / "agent-abc.jsonl"),
                               "session_id": "no-such-session"}), "attended")

    def hook(command, path, cwd=proj):
        p = run(command, cwd=cwd, extra={"transcript_path": str(path)})
        return json.loads(p.stdout)["hookSpecificOutput"] if p.stdout.strip() else None

    out = hook(f"echo x > {O}/x.txt", fixtures["scheduled"])
    check("unattended + outside write: deny", out and out["permissionDecision"], "deny")
    reason = (out or {}).get("permissionDecisionReason", "")
    check("deny reason names verb and target, says report not work around, one line",
          ("`>`" in reason and f"{O}/x.txt" in reason and "Do not work around" in reason
           and "Report the write" in reason and "\n" not in reason), True)
    check("unattended + inside write: silent", hook(f"echo x > {P}/x.txt", fixtures["scheduled"]),
          None)
    check("unattended + read: silent", hook(f"cat {O}/x.txt", fixtures["scheduled"]), None)
    for label in ("scheduled, he answered", "human first", "no origin (older)", "empty file",
                  "garbage"):
        out = hook(f"echo x > {O}/x.txt", fixtures[label])
        check(f"hook: {label} -> ask", out and out["permissionDecision"], "ask")
    out = hook(f"echo x > {O}/x.txt", tx / "nope.jsonl")
    check("hook: missing transcript -> ask", out and out["permissionDecision"], "ask")
    settings(block=False)
    check("write block OFF + unattended: still silent",
          hook(f"echo x > {O}/x.txt", fixtures["scheduled"]), None)
    settings()
    cur = {"hook_event_name": "beforeShellExecution", "command": f"echo x > {O}/x.txt",
           "cursor_version": "1.7", "cwd": "", "workspace_roots": [str(proj)],
           "transcript_path": str(fixtures["scheduled"])}
    p = subprocess.run((sys.executable, str(HOOK), "--harness", "cursor"), input=json.dumps(cur),
                       capture_output=True, text=True, env=env, **NW)
    check("Cursor keeps ask even with a scheduled transcript",
          p.stdout and json.loads(p.stdout).get("permission"), "ask")

print(f"\n{'ALL PASS' if not fails else 'FAILED: ' + repr(fails)}")
sys.exit(1 if fails else 0)

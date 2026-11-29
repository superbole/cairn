#!/usr/bin/env python3
"""Time the per-call hooks the way Claude Code runs them (B137).

    python plugins/cairn/tools/measure_hooks.py              # 7 runs per case
    python plugins/cairn/tools/measure_hooks.py --runs=15 --importtime

Every case is `sh hooks/run.sh <hook>` with a real payload on stdin, exactly the shape in
`hooks/hooks.json`, timed from outside, so the number includes the shell, the interpreter
start and every git child. Baselines (`sh -c :`, a bare Python start, one `git` spawn) say how
much of a hook's time is its own work. `--importtime` adds the slowest imports per hook.

State goes to a throwaway CLAUDE_CONFIG_DIR that is deleted on exit, so a run writes nothing
into the real `~/.claude/reentry-state/`. The project is this checkout. Measured numbers vary a
lot by machine and load: compare runs made on the same machine minutes apart, never a number
from here against one quoted somewhere else.
"""
from __future__ import annotations

import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]
NW = {"creationflags": 0x08000000} if os.name == "nt" else {}


def _sh() -> str | None:
    sh = shutil.which("sh")
    if sh:
        return sh
    git = shutil.which("git")          # Git for Windows: <Git>\cmd\git.exe -> <Git>\usr\bin\sh.exe
    cand = Path(git).resolve().parents[1] / "usr" / "bin" / "sh.exe" if git else None
    return str(cand) if cand and cand.is_file() else None


def _bash(command: str) -> dict:
    return {"tool_name": "Bash", "tool_input": {"command": command}}


CASES = [
    ("staged_review_guard.py", "PreToolUse", _bash("ls -la")),
    ("staged_review_guard.py", "PreToolUse", _bash("git status")),
    ("staged_review_guard.py", "PreToolUse", _bash("git log --oneline -5")),
    ("staged_review_guard.py", "PreToolUse", _bash("git diff --cached")),
    ("staged_review_guard.py", "PreToolUse", _bash("git commit -m x")),
    ("shell_write_guard.py", "PreToolUse", _bash("ls -la")),
    ("shell_write_guard.py", "PreToolUse", _bash("git log --oneline -5 > /dev/null")),
    ("shell_write_guard.py", "PreToolUse", _bash("echo x > ../sibling/x.txt")),
    ("repo_recorder.py", "PostToolUse", _bash("ls -la")),
    ("repo_recorder.py", "PostToolUse", _bash("gh pr view https://github.com/o/r/pull/1")),
    ("repo_recorder.py", "PostToolUse",
     {"tool_name": "Write", "tool_input": {"file_path": str(REPO / "x.txt")}}),
]


def _time(argv, stdin="", env=None, runs=7) -> list[float]:
    out = []
    for _ in range(runs):
        start = time.perf_counter()
        subprocess.run(argv, input=stdin, cwd=REPO, env=env, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=60, **NW)
        out.append(time.perf_counter() - start)
    return out


def _row(label: str, times: list[float]) -> None:
    print(f"  {statistics.median(times) * 1000:7.0f} ms median  {max(times) * 1000:7.0f} ms worst"
          f"   {label}")


def _importtime(hook: str, payload: str, env: dict, top: int = 6) -> None:
    p = subprocess.run((sys.executable, "-X", "importtime", str(PLUGIN / "hooks" / hook)),
                       input=payload, cwd=REPO, env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60, **NW)
    rows, total = [], 0
    for ln in p.stderr.splitlines():          # "import time: <self us> | <cumulative us> | name"
        parts = ln.removeprefix("import time:").split("|")
        if len(parts) == 3 and parts[1].strip().isdigit():
            total += int(parts[0])
            rows.append((int(parts[1]), parts[2].rstrip()))
    print(f"    imports for {hook}: {total / 1000:.0f} ms self-time in all; slowest cumulative:")
    for cum, name in sorted(rows, reverse=True)[:top]:
        print(f"      {cum / 1000:6.1f} ms {name}")


def main(argv: list[str]) -> int:
    runs = next((int(a.split("=", 1)[1]) for a in argv if a.startswith("--runs=")), 7)
    sh = _sh()
    if not sh:
        print("no `sh` on this machine -- hooks run through hooks/run.sh, so nothing to time")
        return 1
    with tempfile.TemporaryDirectory(prefix="measure-hooks-") as cfg:
        env = {**os.environ, "CLAUDE_CONFIG_DIR": cfg, "CLAUDE_PROJECT_DIR": str(REPO),
               "CLAUDE_PLUGIN_ROOT": str(PLUGIN), "CLAUDE_CODE_SESSION_ID": "measure-hooks"}
        print(f"{runs} runs per case, project {REPO.name}, {sys.platform}\n\nbaselines")
        _row("sh -c :", _time((sh, "-c", ":"), env=env, runs=runs))
        _row("python -c pass", _time((sys.executable, "-c", "pass"), env=env, runs=runs))
        _row("git rev-parse --show-toplevel",
             _time(("git", "rev-parse", "--show-toplevel"), env=env, runs=runs))
        _row("git diff --cached --name-only",
             _time(("git", "diff", "--cached", "--name-only"), env=env, runs=runs))
        if os.name == "nt":                   # what the old URL-as-path guess cost (B137)
            _row("is_dir() on //example.com/x (a UNC share lookup; first run is the cold one)",
                 _time((sys.executable, "-c", "import pathlib; pathlib.Path('//example.com/x')"
                        ".is_dir()"), env=env, runs=runs))
        hook_run = str(PLUGIN / "hooks" / "run.sh")
        last = None
        for hook, event, payload in CASES:
            if hook != last:
                print(f"\n{hook} ({event})")
                last = hook
            body = json.dumps({"hook_event_name": event, "session_id": "measure-hooks",
                               "cwd": str(REPO), **payload})
            what = payload["tool_input"].get("command") or payload["tool_name"]
            _row(what, _time((sh, hook_run, hook), body, env, runs))
        if "--importtime" in argv:
            print()
            for hook in dict.fromkeys(h for h, _, _ in CASES):
                _importtime(hook, json.dumps({"hook_event_name": "PreToolUse",
                                              "session_id": "measure-hooks", "cwd": str(REPO),
                                              **_bash("git commit -m x")}), env)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

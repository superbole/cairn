#!/usr/bin/env python3
"""Is anybody there? `classify(payload)` -> "unattended" | "attended" | "unknown" (B163, D68).

THE SIGNAL, AND HOW IT WAS CHOSEN (measured 2026-11-29 on one machine)
-------------------------------------------------------------------
Every user entry in a Claude Code transcript carries an `origin`. A run fired by a desktop
scheduled task starts with one whose `origin` is

    {"kind": "task-notification", "subkind": "scheduled-trigger", "fireReason": "scheduled"}

1,282 of the machine's 1,496 transcripts start that way (`cairn-afk-*`, `claude-inbox-check`, ...),
and in every one the trigger is the FIRST user entry. Attended sessions start with
`origin.kind == "human"` or, in older transcripts, no `origin` at all. In 8 scheduled runs the user
later typed into the session; those entries are `origin.kind == "human"`, so a run someone opens and
answers counts as attended again.

Rejected, and why:
- `CLAUDE_CODE_SESSION_ATTENDED`: the CLI derives it from interactive / entrypoint / session kind,
  never from the scheduled-run flag, and a desktop scheduled run has the same `claude-desktop`
  entrypoint as an attended one. Never captured from a real scheduled run.
- `CLAUDE_CODE_HOST_SCHEDULED_RUN`: a host-to-CLI variable, stripped from child environments.
- `permission_mode`: `auto` in both.
- The `afk/` branch prefix: misses the scheduled tasks that run on `main`.

FAILURE POSTURE
---------------
Anything it cannot read or parse is "unknown", and every caller treats "unknown" like
"attended". A detection miss is never worse than having no detection. Never raises.
"""
from __future__ import annotations

import json
import os

UNATTENDED, ATTENDED, UNKNOWN = "unattended", "attended", "unknown"
_USER = b'"user"'          # cheap pre-filter; Claude Code writes `"type":"user"`, compact


def _main_transcript(payload: dict):
    """The session's own transcript. A subagent's tool call can carry the subagent's transcript
    (`<project>/<session_id>/subagents/agent-*.jsonl`); its first prompt is the agent brief, which
    says nothing about who is there, so prefer `<project>/<session_id>.jsonl`."""
    path = payload.get("transcript_path")
    if not isinstance(path, str) or not path:
        return None
    sid = payload.get("session_id")
    if isinstance(sid, str) and sid and os.path.splitext(os.path.basename(path))[0] != sid:
        d = os.path.dirname(path)
        while d and os.path.dirname(d) != d:
            if os.path.basename(d) == sid:
                cand = os.path.join(os.path.dirname(d), sid + ".jsonl")
                if os.path.isfile(cand):
                    return cand
                break
            d = os.path.dirname(d)
    return path


def _user_entries(path: str):
    """Main-thread user entries that are not only tool results, in order."""
    with open(path, "rb") as f:
        for line in f:
            if _USER not in line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            if not isinstance(d, dict) or d.get("type") != "user" or d.get("isSidechain"):
                continue
            c = (d.get("message") or {}).get("content") if isinstance(d.get("message"), dict) \
                else None
            if isinstance(c, list) and c and all(isinstance(x, dict) and
                                                 x.get("type") == "tool_result" for x in c):
                continue
            yield d


def _origin(d: dict) -> dict:
    o = d.get("origin")
    return o if isinstance(o, dict) else {}


def classify(payload) -> str:
    try:
        if not isinstance(payload, dict):
            return UNKNOWN
        path = _main_transcript(payload)
        if not path:
            return UNKNOWN
        entries = _user_entries(path)
        first = next(entries, None)
        if first is None:
            return UNKNOWN
        if _origin(first).get("subkind") != "scheduled-trigger":
            return ATTENDED                                    # one short read, then out
        for d in entries:
            if _origin(d).get("kind") == "human":
                return ATTENDED                                # someone opened the run and answered
        return UNATTENDED
    except Exception:
        return UNKNOWN


if __name__ == "__main__":                                     # debugging: payload on stdin
    import sys
    try:
        print(classify(json.loads(sys.stdin.read() or "{}")))
    except Exception:
        print(UNKNOWN)

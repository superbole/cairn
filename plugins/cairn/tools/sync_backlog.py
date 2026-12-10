#!/usr/bin/env python3
"""Reconcile `BACKLOG.md` with the project's issue host. Run by `/cairn:wrap`, never by a hook.

`BACKLOG.md` is the backlog (see `hooks/backlog_file.py` for why the inversion happened).
The issue host is the copy that reaches their phone, survives a lost machine, and lets other
people file work. This script is the bridge, and it runs where a human is watching — unlike
the session-start path, it is allowed to be slow and allowed to print.

**GitHub AND GitLab, since v1.34.0** (issue #11). Everything host-specific lives in
`hooks/issue_host.py`; this file has no `gh` or `glab` in it and does not know which one ran.
The host is detected from the git remote, so a work repo on `git2.example-corp.net` syncs exactly
as the plugin's own source repo does on `github.com` — before this, the whole work side of the portfolio was
permanently outside the sync layer while reporting, correctly, that nothing was lost.

WHAT IT DOES, ALL DERIVED FROM THE FILE — there is no outbox to keep in step:

  item with no `issue #N`      → create the issue, write the number back into the file
  item marked `closed`         → close the issue, then drop the item from the file
  open issue not in the file   → append it as an item, marked `inbound`
  every synced item            → ensure `backlog` + `afk`/`hitl` labels match the file

Derivation is the whole design. An explicit queue of pending mutations is one more thing
that can drift from reality, and the state it would record is already written in the file
in a form they can read on a phone.

OFFLINE IS NOT AN ERROR. No CLI, not authenticated, no remote, no network: print one line
and exit 0. The wrap continues, `BACKLOG.md` is already written, and the next wrap on a
connected machine pushes everything at once. A wrap must never fail over the backlog —
that rule predates this file and is the reason the local layer now exists at all.

DRY RUN by default in one direction only: `--pull` never deletes local items, and nothing
here ever closes an issue that the file does not say is closed.

FLAGS GO THROUGH `argparse`, AND THAT IS A SAFETY PROPERTY, NOT TIDINESS. This script used to
read `sys.argv` by hand, so an unrecognised flag fell straight through to the default -- the
REAL sync. Two agents ran `--help` on 2026-08-30 expecting usage text and pushed issue bodies
to GitHub instead: an outward-facing write nobody chose. `argparse` gives `--help` for free and
turns an unknown flag into exit 2 before a single host call. `--dry-run` is the other half of
the same fix: a way to ask what a sync WOULD do. It makes read-only calls -- it cannot report a
drifted body without reading the remote one -- and no write of any kind, local or remote.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hooks"))

try:
    import backlog_file
    import fence_scan
    import issue_host
    import label_backlog
    from reentry_state import project_root, project_root_source
except Exception as exc:                                    # pragma: no cover
    print(f"backlog sync skipped: cannot import the plugin's own modules ({exc})")
    sys.exit(0)

try:                                 # same guard as label_backlog.py: the log lines carry
    sys.stdout.reconfigure(encoding="utf-8")   # "·" and "—", which a cp1252 console mangles
except Exception:
    pass


def _body(it: dict) -> str:
    """The issue body. Carries the fields the Queue needs, so a pull can requeue it."""
    head = []
    if it.get("model"):
        head.append(f"**{it['model']}**")
    if it.get("effort"):
        head.append(f"effort **{it['effort']}**")
    if it.get("attend"):
        head.append(f"**{it['attend']}/{it['mode']}**" if it.get("mode") else f"**{it['attend']}**")
    lead = " · ".join(head)
    text = (it.get("text") or "").strip()
    tail = f"\n\n_Synced from `BACKLOG.md` (item B{it['n']}) by the reentry plugin._"
    return (lead + "\n\n" + text).strip() + tail


_FOOTER_RE = re.compile(r"_Synced from `BACKLOG\.md` \(item B(\d+)\)")


def _footer_item(body: str | None) -> int | None:
    """The item number in this sync's own footer (`_body()`), or None (B92/B100)."""
    m = _FOOTER_RE.search(body or "")
    return int(m.group(1)) if m else None


def _labels_for(it: dict) -> list[str]:
    out = ["backlog"]
    att = (it.get("attend") or "").upper()
    if att in ("AFK", "HITL"):
        out.append(att.lower())
    return out


def _norm_text(s: str) -> str:
    """Line endings and trailing space are not a difference worth a round trip to the host."""
    return "\n".join(ln.rstrip() for ln in (s or "").replace("\r\n", "\n").strip().splitlines())


def list_issues(host) -> dict[int, dict] | None:
    """Open issues by number, or None if the host could not be reached.

    Fetched ONCE per sync and shared by `push` and `pull`. `push` needs it to answer a question
    it could not previously ask — "is the copy on the host still what the file says?"

    The dicts are `issue_host`'s NORMALISED shape — flat `author`, `labels` as plain strings —
    so nothing below this line depends on which provider answered.
    """
    issues, err = host.list_issues()
    if issues is None:
        return None
    return {i["number"]: i for i in issues if i.get("number")}


def known_issue_numbers(host) -> set[int] | None:
    """Every issue number on the host, ANY state — one extra `issue list` call, not one per item.

    WHY (B37). The sync treats a claimed ``issue `#N` `` as proof #N exists and skips filing —
    nothing ever checked the number against the remote, so a hand-written or invented one
    silently suppressed the filing it was meant to record. Hit live: `issue #36` written before
    any issue existed; the sync reported "16 pullable ... 1 change(s)" and filed nothing, a
    clean success line over a no-op.

    `list_issues()` above is OPEN issues only (that is what `pull()` needs), so it cannot tell
    "claims a closed issue" from "claims one that never existed" — this asks once, across every
    state, purely to answer "does this number exist at all". None means the host could not be
    reached for this second call; the caller must skip the check rather than read absence as
    proof of a bogus number.

    `limit=None` (B82, 2026-09-05): this used to fall through to `list_issues`' default
    `limit=100`, so every issue below the newest hundred silently fell out of "known" and was
    reported as not existing "in ANY state". Measured on `atlas`: 137 issues total, only the
    newest 100 seen, 31 real items wrongly flagged bogus (30 false, 1 real) — a wolf-crying
    check is worse than no check. `limit=None` means every backend pages until it is genuinely
    exhausted, rather than swapping in a bigger number the repo would just as surely outgrow.
    """
    issues, err = host.list_issues(state="all", limit=None)
    if issues is None:
        return None
    return {i["number"] for i in issues if i.get("number")}


def bogus_issue_report(items: list[dict], known: set[int] | None) -> list[str]:
    """Log lines for B37: an item claiming an issue number that does not exist, in ANY state.

    `known=None` means the host could not be asked (the extra listing failed or was
    unreachable) — absence of proof is not proof of a bogus number, so nothing is reported.
    Excludes `closed` items: they are either gated by B45 already or on their way out of the
    file regardless, and the harm B37 guards against — a claimed number silently suppressing a
    NEW filing — only applies to an open one.
    """
    if known is None:
        return []
    bogus = [it for it in items
             if it.get("issue") and not it.get("closed") and it["issue"] not in known]
    if not bogus:
        return []
    out = [f"backlog: {len(bogus)} item(s) claim an issue number not found on the issue host "
           f"(B37) — filing stays suppressed for these until the number is fixed or cleared:"]
    for it in bogus:
        out.append(f"  · B{it['n']}. {it['title'][:50]} — claims issue #{it['issue']}")
    return out


# B92: paths this repo already treats as HISTORY rather than STATUS. History RECORDS that an
# item existed (`CHANGELOG.md`, an incident log, a decision record, an archived review dossier);
# status ASSERTS an item is still LIVE (`NEXT.md`, a brief, a `blocked by Bn` line). Only the
# second kind is worth a warning. Measured: closing B87 hit 22 lines here, 0 of them a real
# stale pointer (the CHANGELOG.md entry, `skills/wrap/references/incidents.md`,
# `docs/decisions.md`, a design doc whose whole subject was B87, an archived review dossier, and
# NEXT.md's own "B87 shipped" footer note); closing B99 hit 6, also 0/6, and the exact same run
# minutes later hit 11 once the CHANGELOG.md entry recording the close existed — the warning grew
# in proportion to how well the close was documented. The plugin's own `rules/CLAUDE.md` already
# draws this exact line (CHANGELOG.md = history, NEXT.md = status); this only makes the scanner
# agree with a split the repo already keeps by hand. Crude, on purpose — see the module-level
# reasoning next to `push_check.py`'s `NOTHING_TO_HOLD` for why a rule that can be checked beats
# one that has to be guessed: a wrong guess about prose would silence a REAL stale pointer, which
# is the original B76 case (`NEXT.md`'s D3 pointing at a dropped B46) this mechanism exists for.
_HISTORICAL_EXACT = ("changelog.md", "docs/decisions.md")

# B92's SECOND discriminator — inside a file that IS scanned, a line that itself says the id is
# done is a citation, not a pointer. Deliberately NOT the primary mechanism (that is the path
# rule above): this only ever SUPPRESSES a hit inside an already-scanned file, on an exact,
# checkable token — never the reverse, and never applied to decide which FILES get scanned.
# Kept to words an item has explicitly named; guessing at synonyms is exactly the
# prose-sniffing this file was told not to do. `fixed` added by B13: the lines it flagged live
# said "fixed", a closing word the original three did not know.
_CLOSING_TOKEN_RE = re.compile(r"\b(closed|shipped|dropped|fixed)\b", re.IGNORECASE)


# `.../skills/<any-one-segment>/references/incidents.md`, at ANY depth — in THIS repo that is
# `plugins/cairn/skills/{next,wrap}/references/incidents.md`, six segments from the project
# root, not the four a root-level `skills/` folder would need. End-anchored so it only ever
# matches the exact incidents.md leaf, never a sibling like `incidents.md.bak` or a deeper file
# that merely sits under a `references` directory.
_INCIDENTS_LOG_RE = re.compile(r"(^|/)skills/[^/]+/references/incidents\.md$")


def _is_historical_path(rel: str) -> bool:
    """True for a repo-relative path (forward slashes, any case) that is HISTORY, not status.

    Exact matches: `CHANGELOG.md`, `docs/decisions.md`. Prefix match: anything under
    `docs/review/` (an archived dossier included — `docs/review/archive/...` still starts with
    `docs/review/`). Shape match: `.../skills/<any>/references/incidents.md` at any nesting
    depth — this plugin's own two incident logs, and the same shape a project that copies the
    pattern would use.
    """
    rel = rel.replace("\\", "/").lower()
    if rel in _HISTORICAL_EXACT:
        return True
    if rel.startswith("docs/review/"):
        return True
    if _INCIDENTS_LOG_RE.search(rel):
        return True
    return False


def _is_pointer_line(ln: str, n: int, in_queue: bool) -> bool:
    """B21: True when id `Bn` sits in a STRUCTURED position on this line (a pointer), False when
    it sits inside a sentence (a citation).

    Pointer shapes: a markdown link naming the id (in the link text or the target); a
    `blocked by Bn` field (the id directly after `blocked by`, alone or in a comma/`and`/`+`
    list of ids); an `-> Bn` / `→ [path] Bn` arrow; any numbered list line inside NEXT.md's
    `## Queue` section. Everything else -- `Related: Bn`, `see Bn`, `same as Bn`, `family as
    Bn`, a parenthesised mention, plain prose -- is a citation: the record that the item
    existed, which is not ours to delete or to warn about. An exact question about the line's
    shape, not prose-sniffing; a wrong "pointer" costs one warning line, a wrong "citation"
    would hide a real stale pointer, so every shape here is one a pointer is genuinely written in.
    """
    b = rf"\bB{n}\b"
    if in_queue and re.match(r"^\s*\d+\.\s", ln):
        return True
    if re.search(rf"\[[^\]]*{b}[^\]]*\]\([^)]*\)", ln) or re.search(rf"\]\([^)]*{b}[^)]*\)", ln):
        return True
    if re.search(rf"\bblocked (?:by|on)\s+(?:`?[A-Za-z]\d+`?\s*(?:,|and|\+|/)?\s*)*`?{b}", ln,
                 re.IGNORECASE):
        return True
    if re.search(rf"(?:→|->)\s*`?(?:[\w./\-]+\s+)?{b}", ln):
        return True
    return False


def orphaned_pointers_report(root: Path, dropped_ids: set[int]) -> list[str]:
    """Log lines for B76: warn about anything else in the repo still pointing at an id this
    sync is about to drop from `BACKLOG.md`.

    WHY (B76, sibling of B75). A dropped closed item vanishes from the one file `parse()`
    reads, but nothing else in the repo that named it gets touched — and those references
    (`NEXT.md`'s `## Decisions`, its footer, a brief, a `blocked by Bn` line) are exactly what a
    re-entering session reads FIRST. Live instance, 2026-09-05: `NEXT.md`'s D3 still pointed
    `→ BACKLOG.md B46` hours after B46 was dropped, and a session reading it concluded the sync
    had deleted seven OPEN items and was three minutes from restoring 351 lines of correctly
    closed work. The stale pointer was the whole reason the wrong conclusion looked evidenced.

    B92: a raw grep for the id treats a `CHANGELOG.md` entry the same as a live `NEXT.md`
    pointer, and in practice almost every hit is the former — see `_is_historical_path`'s
    docstring for the measured counts. Scans `NEXT.md`, `BACKLOG.md`, `README.md`,
    `briefs/**/*.md` and `docs/**/*.md`, MINUS `_is_historical_path` (which drops
    `CHANGELOG.md`, `docs/decisions.md`, `docs/review/**` and `skills/*/references/incidents.md`
    from the scan entirely), then drops any remaining line that itself carries a
    `_CLOSING_TOKEN_RE` hit (a sentence that already says the id shipped/closed/dropped).
    `BACKLOG.md` gets one extra exemption: the heading line of the item BEING dropped is not a
    pointer TO it, it IS it — still on disk because this report runs before
    `backlog_file.write()` regenerates the file — so only that one line is skipped; a
    DIFFERENT item's `blocked by Bn` line is exactly the live case worth keeping BACKLOG.md in
    the scan for.

    B21: of what is left, only a line where the id sits in a STRUCTURED position counts
    (`_is_pointer_line`); the id inside a sentence is a citation and is not reported.

    REPORTS, NEVER REWRITES — same reasoning as B23: a tool editing prose it does not
    understand is a much larger blast radius than a line telling a human where to look.
    """
    if not dropped_ids:
        return []
    root = Path(root)
    candidates: list[Path] = []
    for name in ("NEXT.md", "CHANGELOG.md", "BACKLOG.md", "README.md"):
        p = root / name
        if p.is_file():
            candidates.append(p)
    for sub in ("docs", "briefs"):
        d = root / sub
        if d.is_dir():
            candidates += sorted(p for p in d.rglob("*.md") if p.is_file())

    hits: list[str] = []
    for p in candidates:
        try:
            rel = p.relative_to(root).as_posix()
        except ValueError:
            rel = str(p).replace("\\", "/")
        if _is_historical_path(rel):
            continue
        try:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            continue
        is_backlog = rel.lower() == "backlog.md"
        is_next = rel.lower() == "next.md"
        in_queue = False
        for i, ln in enumerate(lines, start=1):
            if is_next and re.match(r"^#{1,6}\s", ln):
                in_queue = bool(re.match(r"^#{1,6}\s*Queue\b", ln, re.IGNORECASE))
            for n in sorted(dropped_ids):
                if not re.search(rf"\bB{n}\b", ln):
                    continue
                if is_backlog and re.match(rf"^#+\s*B{n}\b", ln.strip()):
                    continue                             # the dropped item's own heading
                if _CLOSING_TOKEN_RE.search(ln):
                    continue                             # a citation, not a live pointer
                if not _is_pointer_line(ln, n, in_queue):
                    continue                             # B21: id inside a sentence = citation
                hits.append(f"  · {rel}:{i} — still names B{n}, which this sync is about "
                            f"to drop: {ln.strip()[:80]}")
    if not hits:
        return []
    out = [f"backlog: {len(hits)} reference(s) elsewhere still name an item this sync is about "
           f"to drop (B76) — they will point at nothing once BACKLOG.md is rewritten; fix them "
           f"by hand:"]
    out += hits
    return out


def _update_body(host, it: dict, remote: dict, dry: bool = False) -> str | None:
    """Re-push title/body when the file has moved on. One log line, or None if in step.

    WHY THIS EXISTS (issue #9, 2026-08-29). `gh issue create --body` ran once and nothing ever
    wrote a body again — only `--add-label`. So the moment an item's text changed in `BACKLOG.md`
    the remote copy went stale SILENTLY, and the sync reported "no changes" because it compared
    nothing but labels. Caught within an hour of filing B8: the file was corrected, the sync ran
    clean, and the issue still carried the superseded framing.

    That contradicts the claim the whole v1.18.0 inversion rests on — the file is the writer and
    the host is the copy. A copy that only ever reflects the first draft is worse than no copy,
    because the issue tracker is what they read on their phone, which is exactly when they cannot see
    the file.

    **Never touches an issue somebody else filed.** An `inbound` item's `text` IS the remote body,
    so re-rendering it through `_body()` would wrap another person's issue in our fields header and
    push it back over theirs.
    """
    if it.get("inbound"):
        return None
    want_title, want_body = it["title"], _body(it)
    same_title = _norm_text(remote.get("title") or "") == _norm_text(want_title)
    same_body = _norm_text(remote.get("body") or "") == _norm_text(want_body)
    if same_title and same_body:
        return None

    what = "title + body" if not (same_title or same_body) else (
        "title" if not same_title else "body")
    if dry:
        return f"  · would update #{it['issue']} {what} — B{it['n']} {it['title'][:44]}"

    ok, err = host.update(it["issue"],
                          title="" if same_title else want_title,
                          body="" if same_body else want_body)
    if not ok:
        return f"  ! B{it['n']} — could not update #{it['issue']}: {err} (file is still right)"
    return f"  · updated #{it['issue']} {what} — B{it['n']} {it['title'][:44]}"


def push(host, items: list[dict], root: Path, repo: str,
         remote: dict[int, dict] | None = None,
         closed: set[int] | None = None,
         dry: bool = False) -> list[str]:
    """Create, close, label and re-body. Mutates `items` in place; the caller writes the file.

    Adds every issue number it CLOSES to `closed`, which `pull` must then ignore. Sharing one
    issue listing between the two halves (v1.21.1) made that mandatory: the listing is fetched
    before anything closes, so a just-closed issue is still "open" in it AND no longer in `items`,
    which is exactly `pull`'s definition of an issue to bring back in. The first run after the
    v1.21.1 change closed #9 and immediately re-filed it as B10.

    B45: closing an item deletes it from BOTH copies, so `CHANGELOG.md` becomes the only
    surviving record — and nothing previously checked one was written. Gated by
    `backlog_file.changelog_covers()` BEFORE the close-and-drop, not just before the drop: an
    issue closed on the host with no local record left is the same loss the file-side check
    exists to prevent, just moved one step earlier.
    """
    log: list[str] = []
    keep: list[dict] = []
    claimed = {it["issue"] for it in items if it.get("issue")}   # B13's title match skips these
    for it in items:
        if it.get("closed"):
            status = backlog_file.changelog_status(root, it)
            if status == "uncovered":
                log.append(f"  · kept B{it['n']} — closed {it['closed']} but no CHANGELOG.md "
                           f"entry since then names it (B45); add one, or the sync will keep "
                           f"deferring this")
                keep.append(it)
                continue
            if status == "no-changelog":
                # NOT the same as "uncovered", and blocking here would be a permanent stall
                # rather than a safety measure: 6 of the 9 tracked projects have no
                # CHANGELOG.md at all (measured 2026-09-05), so the entry this gate waits for
                # is one nobody is ever going to write. Say what cannot be verified, and let
                # the close proceed — which is exactly the behaviour before B45 shipped.
                #
                # B83: "no-changelog" collapses two different facts — no file at all, vs. a
                # real file with no heading `_CHANGELOG_DATE_RE` recognises (e.g. `atlas`'s
                # `### rev N — YYYY-MM-DD — ...` headings, before that pattern was broadened).
                # Naming a MISSING file when the real problem was an unparsed one reads as "the
                # tool is broken" and stops a reader from looking further (observed twice) — so
                # ask which one this actually is before picking the wording.
                reason = backlog_file._changelog_unreadable_reason(root)
                if reason == "unparseable":
                    log.append(f"  · B{it['n']} closed {it['closed']} — this project HAS a "
                               f"CHANGELOG.md, but no heading in it matches a dated entry "
                               f"(B83), so the record could NOT be verified (B45). "
                               f"Closing anyway; the item is about to exist nowhere.")
                elif reason == "empty":
                    log.append(f"  · B{it['n']} closed {it['closed']} — this project's "
                               f"CHANGELOG.md has no entries yet, so the record could NOT be "
                               f"verified (B45). Closing anyway; the item is about to exist "
                               f"nowhere.")
                else:
                    log.append(f"  · B{it['n']} closed {it['closed']} — this project has no "
                               f"CHANGELOG.md, so the record could NOT be verified (B45). "
                               f"Closing anyway; the item is about to exist nowhere.")
            if not it.get("issue"):
                # B13: "never filed" and "filed, number lost" look IDENTICAL in the file — a
                # closed item with no `issue` field — and the drop is only safe for the first.
                # Live: #129 was filed, its number never reached the file, the item was
                # closed, this branch dropped it, and the same run's pull re-imported #129 as a
                # new item. So ask the open listing first; exactly one unclaimed open issue with
                # this title means the number was lost, and the item closes it like any other.
                if remote is None:
                    log.append(f"  ! kept B{it['n']} — closed with no issue number, and the "
                               f"host's open issues could not be listed, so 'never filed' "
                               f"cannot be told from 'filed, number lost' (B13); the next "
                               f"connected sync decides")
                    keep.append(it)
                    continue
                want = _norm_text(it["title"]).casefold()
                match = sorted(n for n, r in remote.items()
                               if n not in claimed
                               and _norm_text(r.get("title") or "").casefold() == want)
                if len(match) > 1:
                    log.append(f"  ! kept B{it['n']} — closed with no issue number, and "
                               f"{len(match)} open issues carry its title "
                               f"({', '.join(f'#{n}' for n in match)}); add the right "
                               f"`issue #N` by hand (B13)")
                    keep.append(it)
                    continue
                if match:
                    it["issue"] = match[0]
                    claimed.add(match[0])
                    log.append(f"  · B{it['n']} had no issue number, but open #{match[0]} "
                               f"carries its title — treating it as filed, number lost (B13)")
            if it.get("issue"):
                if dry:
                    log.append(f"  · would close #{it['issue']} — "
                               f"B{it['n']} {it['title'][:50]}")
                    if closed is not None:
                        closed.add(it["issue"])
                    continue
                ok, err = host.close(it["issue"],
                                     f"Done {it['closed']} — see CHANGELOG.md.")
                if not ok:
                    log.append(f"  ! B{it['n']} — could not close #{it['issue']}: {err} (kept)")
                    keep.append(it)
                    continue
                log.append(f"  · closed #{it['issue']} — B{it['n']} {it['title'][:50]}")
                if closed is not None:
                    closed.add(it["issue"])
            else:
                log.append(f"  · {'would drop' if dry else 'dropped'} B{it['n']} "
                           f"(closed, never synced)")
            continue                                     # dropped from the file entirely
        if not it.get("issue"):
            # B92: a run that died between create and write-back left an issue whose footer
            # names this item. Adopt it instead of filing a twin.
            mine = sorted(n for n, r in (remote or {}).items()
                          if n not in claimed and _footer_item(r.get("body")) == it["n"])
            if mine:
                it["issue"] = mine[0]
                claimed.add(mine[0])
                log.append(f"  · B{it['n']} had no issue number, but open #{mine[0]} carries "
                           f"its sync footer — {'would adopt' if dry else 'adopted'} it (B92)")
            elif dry:
                log.append(f"  · would file a new issue — B{it['n']} {it['title'][:50]}")
            else:
                num, err = host.create(it["title"], _body(it), _labels_for(it))
                if num is None:
                    log.append(f"  ! B{it['n']} — could not file: {err} (stays local)")
                else:
                    it["issue"] = num
                    log.append(f"  · filed #{num} — B{it['n']} {it['title'][:50]}")
        else:
            want = _labels_for(it)
            if dry:
                # Only reportable when the remote listing actually carries this issue --
                # an empty label set on a missing issue would read as "all of them missing".
                rem = (remote or {}).get(it["issue"])
                if rem is not None:
                    have = {str(l).lower() for l in (rem.get("labels") or [])}
                    gap = [lb for lb in want if lb.lower() not in have]
                    if gap:
                        log.append(f"  · would add label(s) {', '.join(gap)} to "
                                   f"#{it['issue']} — B{it['n']}")
            else:
                host.add_labels(it["issue"], want)
            if remote is not None and it["issue"] in remote:
                line = _update_body(host, it, remote[it["issue"]], dry)
                if line:
                    log.append(line)
        keep.append(it)
    items[:] = keep
    return log


# A heading-shaped line: ANY leading whitespace, one to six `#`, then whitespace or end of line.
# Wider than markdown on purpose. A four-space-indented `## 12.` is code to a renderer, but
# `_contain_body()`'s own `.strip()` and `render()`'s both remove leading whitespace from the
# first line, which would put it at column 0 as an item heading. And `\s` (not `[ \t]`) because
# `_ITEM_RE`'s `\s+` also accepts a no-break space, which text pasted from a web page carries.
_HEADING_RE = re.compile(r"^(\s*)(#{1,6})(?=\s|$)")
# The text the B75 floor marker needs. `_LAST_ID_MARKER_RE` is
# `<!--\s*(?:last|next)-id:\s*(\d+)\s*-->` (both spellings, B67), run over the WHOLE file, so its
# `\s*` spans a line break: rewriting `last-id:` / `next-id:` itself (not only `<!-- last-id:`)
# also defuses a marker split across two lines.
_MARKER_WORD_RE = re.compile(r"(last|next)-id:")


def _contain_body(text: str) -> str:
    """An issue body made safe to append to `BACKLOG.md` as one item's text (B72).

    A pulled body is written into the file verbatim, and the next sync PARSES it. Seen
    2026-09-26: issue #69's body had `## 1. …` and `## 2. …` sub-headings, `_ITEM_RE` read them
    as items 1 and 2 (the `B` is optional since B46), and the next sync filed both as new issues
    under ids spent long ago. Three things in a body can be read as file structure, and each is
    neutralised here, outside fenced blocks only (`parse()` already ignores fenced text, and
    quoted code should stay as written):

      - every heading-shaped line, at any indent, is demoted by two levels (`#` -> `###`,
        `##` -> `####`, capped at six), so no line of a body can reach the `##` level items and
        `_ITEMISH_RE` live on, even after a later strip moves it to column 0;
      - `last-id:` (or the old `next-id:`) gains ` (quoted)` before its colon, so
        `read_last_id_marker()` cannot match a quoted `<!-- last-id: N -->`, even one split
        across lines, and a quote cannot move the floor;
      - an UNCLOSED fence gets its closing line. `_strip_fences()` fences an unclosed block to
        EOF, so without this every item pulled after this one is invisible to `parse()`, and
        the next `write()` would delete it without `unparsed_headings()` noticing.

    Applied to every pulled body, the owner's own issues too: their headings break the parser
    exactly the same way. Line endings become `\\n`, which is what `write()` emits anyway.
    """
    lines = (text or "").splitlines()
    in_fence, _ = fence_scan.mask(lines)
    out = []
    for ln, fenced in zip(lines, in_fence):
        if not fenced and not fence_scan.FENCE_RE.match(ln):
            m = _HEADING_RE.match(ln)
            if m:
                level = min(len(m.group(2)) + 2, 6)
                ln = m.group(1) + "#" * level + ln[m.end():]
            ln = _MARKER_WORD_RE.sub(r"\1-id (quoted):", ln)
        out.append(ln)
    closer = _fence_closer(lines)
    if closer:
        out.append(closer)
    return "\n".join(out).strip()


def _fence_closer(lines: list[str]) -> str | None:
    """The marker that closes a fence still open at the end of `lines`, or None if every fence
    closes. The opener's own marker (```` ``` ```` or `~~~`), so the block reads as intended."""
    _, unclosed_at = fence_scan.mask(lines)
    if unclosed_at is None:
        return None
    opener = fence_scan.FENCE_RE.match(lines[unclosed_at - 1])
    return opener.group(1) if opener else "```"


def _contain_title(title: str) -> str:
    """A pulled issue title made safe for the `## Bn.` line (B72).

    One line: `str.splitlines()` is how `backlog_file` reads the file, so every break it
    recognises (`\\n`, `\\r`, `\\v`, `\\f`, `\\x1c`-`\\x1e`, `\\x85`, `\\u2028`, `\\u2029`) is
    collapsed to a space. Otherwise a title `Hello` + newline + `## 1. Stolen` writes a line of
    its own, item 1 takes the issue number, and the real item has none. And a quoted `last-id:`
    marker is defused, as in a body, because the reader takes the max over the whole file."""
    one = " ".join(p.strip() for p in (title or "").splitlines() if p.strip())
    return _MARKER_WORD_RE.sub(r"\1-id (quoted):", one)


def pull(root: Path, items: list[dict], owner: str,
         remote: dict[int, dict] | None = None,
         skip: set[int] | None = None,
         dry: bool = False) -> list[str]:
    """Bring in issues that are not in the file. NEVER deletes a local item.

    `skip` is what `push` just closed — see its docstring for why that cannot be inferred here.

    Issues the owner filed are pulled too, contained like any other (decided 2026-10-23 on
    `claude-inbox` #14, rejecting "pull only other people's issues"). Issues an agent files
    through the Cursor GitHub app show up authored by the owner, so excluding the owner would
    cut that path. There are no bot accounts to exclude.

    A fence the FILE leaves open is closed before the first append (B72, review of `f47bdba`).
    `_strip_fences()` fences an unclosed block to EOF, so a `## Bn.` heading written after it
    is invisible to `parse()`: the item never records its issue number, the next sync pulls the
    issue again, and a contained body's own closed fence flips the state back, so a heading
    quoted inside it parses as an item. `parse()` leaves such a fence at the end of the last
    item's text (the items after it read as that item's body), so that is where it is closed.
    """
    if remote is None:
        return ["  ! could not list issues"]
    raw = list(remote.values())

    known = {i["issue"] for i in items if i.get("issue")} | (skip or set())
    log: list[str] = []
    n = backlog_file.next_id(root)
    sealed = False
    for iss in raw:
        num = iss.get("number")
        if num in known:
            continue
        if not sealed:
            sealed = True
            last = (items[-1].get("text") or "") if items else ""
            closer = _fence_closer(last.splitlines())
            if closer:
                items[-1]["text"] = last.rstrip() + "\n" + closer
                log.append(f"  · {'would close' if dry else 'closed'} a fence left open at "
                           f"the end of B{items[-1]['n']}, before appending")
        own = _footer_item(iss.get("body"))
        twin = next((i for i in items if i["n"] == own), None) if own else None
        if twin is not None:
            # B92/B100: this sync wrote that issue. Never import it as a new item.
            if not twin.get("issue"):
                twin["issue"] = num
                known.add(num)
                log.append(f"  · #{num} carries B{own}'s sync footer — "
                           f"{'would adopt' if dry else 'adopted'} it as B{own}'s issue")
            else:
                log.append(f"  ! #{num} is a copy of B{own} (#{twin['issue']}), made by this "
                           f"sync — not imported. Close it as a duplicate.")
            continue
        names = {str(l).lower() for l in (iss.get("labels") or [])}
        author = iss.get("author") or ""
        inbound = bool(owner) and author.lower() != owner.lower()
        items.append({
            "n": n,
            # B72: the title lands on the `## Bn.` line itself, so it must stay one line
            "title": _contain_title(iss.get("title") or "") or f"issue #{num}",
            "model": None,
            "effort": None,
            "attend": "AFK" if "afk" in names else ("HITL" if "hitl" in names else None),
            "mode": None,
            "added": date.today().isoformat(),
            "issue": num,
            "queued": False,
            "inbound": inbound,
            "closed": None,
            "text": _contain_body(iss.get("body") or ""),   # B72: never raw into the file
            "body": [],
        })
        log.append(f"  · {'would pull' if dry else 'pulled'} #{num} into B{n}"
                   + (f" — filed by @{author}, NOT by you" if inbound else ""))
        n += 1
    return log


def intake_report(root: Path, items: list[dict], ids_before: set[int],
                  unfiled_before: set[int]) -> list[str]:
    """Warnings for what ARRIVED this run: pulled, or filed for the first time (B100).

    Warn, never hold (D83): a look-alike may be a real second item, and a wrong-home hit is
    a question. Untiered pulls are named so the wrap tiers them in the same run (D84).
    """
    out: list[str] = []
    arrived = [it for it in items if it["n"] not in ids_before or it["n"] in unfiled_before]
    seen = {it["n"] for it in arrived}
    for it in arrived:
        for o, why in backlog_file.similar(it, items):
            if o["n"] in seen and o["n"] < it["n"]:
                continue                                  # the pair is reported once
            out.append(f"  ⚠ B{it['n']} looks like B{o['n']} (shared: {', '.join(why[:6])}). "
                       f"Merge them, or leave both if they differ.")
        refs = backlog_file.foreign_refs(root, it)
        if refs:
            out.append(f"  ⚠ B{it['n']} names {', '.join(refs)}, and none of it is in this "
                       f"repo. Wrong home?")
    untiered = [it for it in arrived if it["n"] not in ids_before
                and not (it.get("model") and it.get("effort") and it.get("attend"))]
    if untiered:
        out.append(f"  ⚠ pulled with no model, effort or attendance: "
                   f"{', '.join('B' + str(it['n']) for it in untiered)}. Tier them in this wrap.")
    return out


def _existing_heading_project(root: Path) -> str:
    """The project name already in `BACKLOG.md`'s `# BACKLOG — <name>` heading, or `""` for a
    file with no heading (or no file) yet.

    B84, first half of the fix: the file is the writer and this sync is a one-directional
    mirror onto the issue host, so the heading is not this script's line to change once it
    already says something. Reading it back before `write()` regenerates the file is how "do
    not rewrite the heading" is honoured without touching `backlog_file.py`'s renderer, which
    this lane does not own.
    """
    try:
        first = backlog_file.path(root).read_text(encoding="utf-8").splitlines()[0]
    except Exception:
        return ""
    m = re.match(r"^#\s*BACKLOG\s*—\s*(.+?)\s*$", first)
    return m.group(1) if m else ""


def _project_name(root: Path) -> str:
    """A project name for a BRAND NEW `BACKLOG.md` heading — never the checkout directory's
    own name, which is a worktree's branch label, not the project (B84).

    `backlog_file.write()` falls back to `Path(root).name` when handed no project name, which
    is correct at a normal checkout but wrong from a git worktree: run from
    `~/atlas-worktrees/decisions`, `Path(root).name` is `decisions`, not `atlas`, and the
    2026-09-05 sync wrote exactly that into the heading. `git rev-parse --git-common-dir`
    always resolves to the MAIN checkout's `.git`, worktree or not — its parent is the real
    project directory. Falls back to the old `Path(root).name` behaviour if git cannot answer
    (never worse than before this fix), and only runs at all when `_existing_heading_project`
    above found nothing to preserve.
    """
    common = issue_host._git(Path(root), "rev-parse", "--git-common-dir")
    if common:
        common_path = Path(common)
        if not common_path.is_absolute():
            common_path = (Path(root) / common_path).resolve()
        if common_path.parent.name:
            return common_path.parent.name
    return Path(root).name


def _read_text(root: Path) -> str | None:
    try:
        return backlog_file.path(root).read_text(encoding="utf-8")
    except OSError:
        return None


def _onto_disk(root: Path, read_at_start: str | None, items: list[dict],
               issue_before: dict[int, int | None]) -> tuple[list[dict], list[str]]:
    """The items to write: `items` as-is if BACKLOG.md is unchanged since the start-of-run read,
    else THIS run's own changes re-applied to the file as it is now (B136).

    The sync reads the file, spends minutes on host calls, then regenerates it. Anything written
    to the file in between, by a parallel session or a `git pull`, was reverted by that write:
    seen 2026-11-06, eight `closed` stamps merged by another session were un-closed. So when the
    file moved, re-parse it and carry over only what this run did: an issue number it filed or
    adopted, a closed item it closed on the host and dropped, and the issues it pulled in. Every
    other line is the file's current text, untouched.

    `issue_before` is each item's issue number at the start-of-run read, keyed by id.
    """
    if read_at_start is None or _read_text(root) == read_at_start:
        return items, []
    notes = ["  · BACKLOG.md changed on disk during this sync; this run's changes were "
             "applied to the current file, not the copy read at the start (B136)"]
    final = {it["n"]: it for it in items}
    fresh = backlog_file.parse(root)
    fresh_ids = {f["n"] for f in fresh}
    out: list[dict] = []
    for f in fresh:
        n = f["n"]
        mine = final.get(n)
        if n in issue_before and mine is None and f.get("closed"):
            continue                                    # closed on the host and dropped here
        if n in issue_before and mine is None:
            notes.append(f"  ! B{n} was closed on the host by this sync, but is open on disk "
                         f"now; kept. Check whether it was reopened on purpose.")
        gained = mine.get("issue") if mine and not issue_before.get(n) else None
        if gained and not f.get("issue"):
            f["issue"] = gained
        out.append(f)
    for n, it in final.items():
        if n in issue_before and n not in fresh_ids and it.get("issue") \
                and not issue_before.get(n):
            notes.append(f"  ! #{it['issue']} was filed for B{n}, but B{n} is no longer in "
                         f"BACKLOG.md; add `issue #{it['issue']}` by hand if it moved")
    pulled = [it for it in items if it["n"] not in issue_before]
    if pulled and out:
        last = out[-1].get("text") or ""
        closer = _fence_closer(last.splitlines())
        if closer:
            out[-1]["text"] = last.rstrip() + "\n" + closer
    return out + pulled, notes


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse before ANYTHING else happens. `--help` and a bad flag must both exit here.

    `argparse` raises `SystemExit`, which is a `BaseException` — so it sails straight past
    the `except Exception` at the bottom of this file that exists to stop a wrap failing
    over the backlog. That guard must never swallow a usage error into a silent exit 0.
    """
    p = argparse.ArgumentParser(
        prog="sync_backlog.py",
        description="Reconcile BACKLOG.md with the project's issue host (GitHub via `gh`, "
                    "GitLab via `glab`). Run by /cairn:wrap.",
        epilog="With neither --push nor --pull, both halves run. The host is detected from "
               "the git remote. Offline is not an error: one line, exit 0, and the next "
               "connected wrap pushes the lot.")
    p.add_argument("--push", action="store_true",
                   help="file, close, label and re-body issues from BACKLOG.md")
    p.add_argument("--pull", action="store_true",
                   help="append open issues BACKLOG.md has never seen (never deletes)")
    p.add_argument("--dry-run", action="store_true",
                   help="report what would change; makes read-only host calls and no write, "
                        "local or remote")
    p.add_argument("--root", metavar="PATH", default=None,
                   help="sync THIS project, ignoring CLAUDE_PROJECT_DIR and the session's "
                        "stamped root (B9)")
    return p.parse_args(argv)


def _cwd_toplevel(cwd: Path | None = None) -> Path | None:
    """The git toplevel of CWD, or None when there is none or git cannot answer."""
    try:
        proc = subprocess.run(("git", "rev-parse", "--show-toplevel"), cwd=cwd or Path.cwd(),
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    out = proc.stdout.strip()
    return Path(out) if proc.returncode == 0 and out else None


def _foreign_root(root: Path, source: str, cwd_top: Path | None) -> bool:
    """True when the root was RESOLVED (not named by `--root`) and belongs to a different git
    repo from the one the shell is standing in. Compared by git toplevel on both sides, so a
    project that is a subdirectory of its repo is not foreign to a shell in that same repo.
    No git repo at the cwd is not a mismatch: there is nothing to disagree with."""
    if source == "--root" or cwd_top is None:
        return False
    try:
        target = _cwd_toplevel(Path(root)) or Path(root).resolve()
        return cwd_top.resolve() != target.resolve()
    except OSError:
        return False


def _root_report(root: Path, source: str, cwd_top: Path | None) -> list[str]:
    """The lines that say WHICH project this run answers for, and REFUSE when the shell is
    standing in a different git repo (B9; a refusal since v1.69.0).

    This was a warning until 2026-11-13. A worktree session in another project ran the sync with no
    `--root`; the session stamp answered with the main checkout, the warning printed, and the
    run went ahead anyway: it rewrote the main checkout's BACKLOG.md from a stale copy while a
    parallel session was editing it (two items' updates reverted) and filed a duplicate issue.
    An agent reads past a warning. A sync rewrites the whole file, so the only safe answer to
    "which repo?" being in doubt is to write nothing until the caller names it."""
    lines = [f"backlog sync root: {root} (from {source})"]
    if _foreign_root(root, source, cwd_top):
        lines.append(f"backlog sync REFUSED: this shell is inside {cwd_top}, but the {source} "
                     f"root is {root}. A sync rewrites BACKLOG.md, so it will not guess which "
                     f"one you meant. Nothing was read or written. Re-run with "
                     f"--root {cwd_top} for the repo you are standing in, or --root {root} "
                     f"if you really meant that one.")
    return lines


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    dry = args.dry_run
    if args.root:
        root, source = Path(args.root).resolve(), "--root"
    else:
        root = project_root() if project_root else Path.cwd()
        source = project_root_source() if project_root_source else "cwd"
    report = _root_report(root, source, _cwd_toplevel())
    for ln in report:
        print(ln)
    if len(report) > 1:
        return 0        # refused; exit 0 because a wrap must never fail over the backlog
    do_push = args.push or not args.pull
    do_pull = args.pull or not args.push

    if not backlog_file.exists(root):
        print("backlog sync skipped: no BACKLOG.md in this project.")
        return 0

    # PRE-FLIGHT, BEFORE A SINGLE HOST CALL. A sync ends by regenerating BACKLOG.md from
    # what it could parse, so a file holding item headings this parser cannot read must not
    # be synced at all — not even the push half, which would file issues for a subset and
    # then be unable to write the numbers back. Found 2026-09-03 in `~/Projects/workspace`:
    # 13 headings written as `## 12.` instead of `## B12.`, none of them parsed, 206 lines
    # one write away from being replaced by 16 pulled issues. That repo had never synced
    # because `gh` is not installed on that machine, so switching the GitLab backend on is
    # exactly what would have armed it.
    stranded = backlog_file.unparsed_headings(root)
    if stranded:
        print(f"backlog sync REFUSED: {len(stranded)} item heading(s) in BACKLOG.md are not "
              f"in the `## Bn. Title` shape this parser reads, and a sync rewrites the whole "
              f"file — it would delete them. Nothing was read or written. Fix the headings "
              f"(or ask an agent to), then re-run:")
        for ln in stranded[:8]:
            print(f"  · {ln}")
        if len(stranded) > 8:
            print(f"  · … {len(stranded) - 8} more")
        return 0

    # B12, the fields-line twin of the guard above: normalise on read, refuse on loss. A
    # sync regenerates every fields line from the parse, so a line holding words the parser
    # cannot place would lose them on the write, and the run would still print a change
    # count. Four items lost `AFK/Auto` exactly that way (2026-09-09). Refuse before any host
    # call, name each item and the words, touch nothing.
    lossy = backlog_file.lossy_fields(root)
    if lossy:
        print(f"backlog sync REFUSED: {len(lossy)} fields line(s) in BACKLOG.md hold words "
              f"a sync would drop when it rewrites the file. Nothing was read or written. "
              f"Put each one in the `` `Model` · effort `x` · `AFK/Mode` · added `date` `` "
              f"shape (or ask an agent to), then re-run:")
        for ln in lossy[:8]:
            print(f"  · {ln}")
        if len(lossy) > 8:
            print(f"  · … {len(lossy) - 8} more")
        return 0

    read_at_start = _read_text(root)
    items = backlog_file.parse(root)

    # B67, the third pre-flight refusal. Two `## Bn.` headings with the same n map to ONE
    # issue number, so a sync files an issue for the second and the two ids are then tangled
    # on the host. Seen 2026-10-02: an agent read the floor marker as "next free", wrote a
    # second `## B103.`, and both the dry run and the real run filed it. `duplicate_ids()`
    # (B79) only fed the session-start line, which runs before a mid-session duplicate exists.
    # Refusing is safe here, unlike at session start: a sync is not how anyone fixes a dup.
    dups = backlog_file.duplicate_ids(items)
    if dups:
        print(f"backlog sync REFUSED: {len(dups)} id(s) in BACKLOG.md belong to more than one "
              f"item, and a sync would file or update the wrong issue. Nothing was read or "
              f"written. Renumber the newer item to the next free id (or ask an agent to), "
              f"then re-run:")
        for n, titles in sorted(dups.items()):
            print(f"  · B{n}: " + " / ".join(t[:50] for t in titles))
        return 0

    # A WARNING, not a looser `_CLOSED_RE` (B30). An undated `closed` marker parses as
    # `closed=None` — indistinguishable from an item that was never closed — so it would
    # otherwise stay open on the host forever with BACKLOG.md insisting it is done. This has
    # to run whether or not a host is reachable: it is a local-file problem, and the file is
    # what they read regardless of connectivity.
    undated = backlog_file.undated_closed_items(items)
    if undated:
        print(f"backlog: {len(undated)} item(s) say `closed` with NO date (B30) — read as "
              f"still OPEN until a date is added:")
        for it in undated:
            print(f"  · B{it['n']}. {it['title'][:60]}")

    host, err = issue_host.detect(root)
    repo = owner = ""
    if host is not None:
        repo, owner, err = host.repo()
    if not repo:
        pull_n, afk, queued = backlog_file.counts(root)
        # "the next wrap where the CLI works will push them" is TRUE for a transient failure
        # (offline, not authenticated, CLI not installed) and FALSE on a host nobody has
        # written a backend for — an unsupported remote never becomes a supported one by
        # waiting. Saying it anyway left the wrap sounding like the sync was pending when
        # nothing would ever pick it up (2026-08-29). `issue_host.is_permanent` is that
        # distinction, generalised past GitHub in v1.34.0.
        # "…until that changes", not "never": every permanent case is permanent until HE does
        # something (add a remote, enable issues, get a backend written), and none of them is
        # fixed by another wrap. That is the distinction the line has to carry — a wrap that
        # sounds like a sync is pending when nothing will pick it up is the 2026-08-29 bug.
        outlook = ("nothing will sync it until that changes — the file IS the backlog and "
                   "loses nothing" if issue_host.is_permanent(err) else
                   "the next wrap where the CLI works will push them")
        where = f" to {host.name}" if host is not None else ""
        print(f"backlog sync{where} skipped ({err or 'no issue host'}) — BACKLOG.md is "
              f"written and holds {pull_n} pullable item(s). Nothing is lost; {outlook}.")
        return 0

    log: list[str] = []
    # ONE listing, shared by both halves: push needs it to notice a body that has drifted from
    # the file (issue #9), and pull needs it to find issues the file has never seen. None means
    # the host was unreachable -- push still creates/closes/labels, pull says so and changes
    # nothing.
    remote = list_issues(host)

    # B37: a claimed `issue #N` is trusted as proof N exists and nothing files in its place --
    # so a hand-written or invented number silently suppresses the filing it was meant to
    # record, and the run reports a clean success line over what was actually a no-op. ONE
    # extra `issue list` call for the lot, not one per item; None means it could not be asked
    # (host unreachable for this second call) and the check is skipped rather than treating
    # absence as proof of a bogus number.
    known = known_issue_numbers(host)
    for ln in bogus_issue_report(items, known):
        print(ln)

    just_closed: set[int] = set()
    ids_before = {it["n"] for it in items}
    issue_before = {it["n"]: it.get("issue") for it in items}
    unfiled_before = {it["n"] for it in items if not it.get("issue")}
    if do_push:
        # B149: a sync outside a wrap (new repo, child merged, "sync them") never ran the
        # wrap's label step, so every add-label failed. Ensure is idempotent; say nothing
        # unless it actually created or failed something.
        if not dry:
            ens = label_backlog.ensure(host, repo)
            if "created" in ens or "FAILED" in ens or "not checked" in ens:
                log.append("  · " + ens)
        log += push(host, items, root, repo, remote, just_closed, dry)
    if do_pull:
        log += pull(root, items, owner, remote, just_closed, dry)
    log += intake_report(root, items, ids_before, unfiled_before)

    # B76: whatever `push()` just decided to drop -- computed as a plain before/after set
    # difference so this works identically whether the drop was real or (in `--dry-run`) only
    # simulated in `items` -- is about to disappear from the one file `parse()` reads. Anything
    # elsewhere that still names it becomes a pointer to nothing; report it before the write
    # that would otherwise make the mismatch silent.
    dropped_ids = ids_before - {it["n"] for it in items}
    for ln in orphaned_pointers_report(root, dropped_ids):
        print(ln)

    if dry:
        print(f"DRY RUN against {repo} on {host.name} — nothing was written, "
              f"here or on {host.name}.")
        for ln in log or ["  · no changes"]:
            print(ln)
        return 0

    try:
        # B84: never `Path(root).name` -- in a git worktree that is the worktree's OWN
        # directory name (a branch label, e.g. `decisions`), not the project. Keep whatever
        # heading is already there; only a brand-new file falls through to a name derived from
        # the real repo, never the checkout directory.
        project = _existing_heading_project(root) or _project_name(root)
        items, notes = _onto_disk(root, read_at_start, items, issue_before)
        log += notes
        backlog_file.write(root, items, project)
    except Exception as exc:
        print(f"backlog sync: {type(exc).__name__} writing BACKLOG.md — nothing was lost "
              f"on {host.name}, but re-check the file.")
        return 0

    pull_n, afk, queued = backlog_file.counts(root)
    print(f"backlog synced with {repo} ({host.name}): {pull_n} pullable"
          + (f", {afk} AFK" if afk else "")
          + (f", {queued} queued" if queued else "")
          + (f", {len(log)} change(s)" if log else ", no changes") + ".")
    for ln in log:
        print(ln)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                # a wrap must never fail over the backlog
        print(f"backlog sync skipped: {type(exc).__name__}")
        sys.exit(0)

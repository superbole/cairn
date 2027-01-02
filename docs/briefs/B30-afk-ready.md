**B30 is not AFK as filed: it needs the reviewer to answer Q1 and Q2 below. With the recommended answers it becomes two small pieces, and both are AFK.**

# B30: shell commands that go wrong on Windows, and the private file that landed in a repo

Groomed 2027-01-02 by the scheduled firing, against v1.86.0. Read from the code; nothing was built or run.

**Prior decisions:** D16 (private names stay outside every repo), D23 and D25 (what the leak check may report), D11 (a profile source inside the project is refused), D31 and D35 (the agent runs cairn scripts through `sh "<root>/hooks/run.sh"`), D67 (the shell-write guard stays quiet when unsure).

## What is still true, and what is not

B30 was filed on 2026-09-07. Checked again:

| B30 says | Now |
|---|---|
| It is unverified whether `test_payload_clean.py` would have caught the file | **It would not.** It reads `plugins/cairn/` and a fixed list of nine public files. A folder named `~` at the repo root is in neither. `check_leak_coverage.py` reads the same set, and its docstring says this case needs its own check |
| `~/` is in `.gitignore` | True, in this repo only. Any other project is as open as before |
| Every command the system hands the user is POSIX | **Mostly no longer true.** The commands in the rules and skills are for the agent, and run through `sh` (D35, pinned by `test_skill_calls.py`). The install and update commands in the README have no `~` in them. No fenced command in the rules, the skills, the README, the guide, `file-formats.md` or `running-a-batch.md` passes `~/` to a program |
| Briefs and watches emit `~/...` | **Still open.** That text is written fresh in each project, and nothing tells the writer which shell the reader has. The incident came from a watch |

Two existing guards look as if they would help, and do not:

- `shell_write_guard.py` always reads `~` as the home folder, also for PowerShell, and `git clone` is not in its list of git commands that write. So it says nothing about the command in the incident.
- `staged_review_guard.py` makes the agent read the diff before a commit, but does not look at what the files are.

One detail for the tests: the incident was a `git clone`, so the stray folder held its own `.git`. Git normally records a nested repo like that as a link, not as its files. A plain copy into the same folder would be added file by file. The check must catch both.

## Questions for the reviewer

### Q1. Where does the stray private file get caught?

- **A.** In two places. At session start, one warning line when the project root holds a folder literally named `~`. At commit, the existing guard refuses when a staged path is inside such a folder, or is a copy of the private profile or names file. Recommended: the first finds it early whoever made it, and the second stops the step that does the damage.
- **B.** At commit only. Less code, no new line at session start. But the guard sees only commits the agent makes, not ones typed in a terminal.
- **C.** A tool run by hand. Nobody would run it on the day it matters.

### Q2. How do commands written for a person stay correct on Windows?

- **A.** One rule and one check. The rule: in a command somebody will run, write `"$HOME/..."` in double quotes, never `~/...`. That form works in bash and in PowerShell, so nobody has to know which shell it is for. The check flags `~/` passed to a program in `NEXT.md` or a queued brief. Recommended.
- **B.** Write the shell's name on every command. It is clear, but it is one more thing for the writer to remember, and the reader still has to translate.
- **C.** Write PowerShell everywhere. Wrong for everyone on Linux, macOS or WSL.

B30 already rules out telling people to run these in bash.

## Stage 1: catch the stray file (if Q1 is A)

**Files:** `hooks/session_orientation.py`, `hooks/staged_review_guard.py`, one new module `hooks/stray_private.py` that both import, and a new `tools/test_stray_private.py`.

1. `stray_home(root)`: true when `<root>/~` is a folder. One file-system check. Do not ask git: in a repo that ignores `~/`, as this one does, git hides the folder.
2. Session start: when it is true, print one line with a warning sign that names the folder, says a command probably passed `~` to a program in PowerShell, and says to look inside before deleting, because it may hold the only copy. Only in a project with a `NEXT.md`. An empty Queue takes a separate path in `main()`, so add the line to both, as B71 did for the divergence banner. Also count it in `urgent`. Otherwise a project with nothing else due tells the agent `STAY QUIET`, and the warning never reaches the person.
3. `private_staged(root, paths)`: the staged paths that either
   - start with `~/`, which also covers a nested repo; or
   - have the same content as the real profile or names file. Find the real files through `REENTRY_PROFILE_SOURCE`, `REENTRY_PRIVATE_NAMES` and the two default paths in the config folder. Compare the staged content (`git show :<path>`) with line endings made equal, since git may store a Windows file differently, and only for paths whose file name matches one of the real files or the two default names.
4. **Exempt the private store itself.** When a real file lives inside the repo being committed, skip the content check for it. Otherwise nobody could commit a change to their own profile.
5. Commit guard: call it in the `commits` branch, after the empty check and before the "was it read" check, because reading the diff does not make this safe. Say which path and why, and that `git restore --staged <path>` takes it out of the commit without deleting it. Any error allows the commit, as everywhere in that hook.

The guard splits the staged list on whitespace today, so a path with a space comes apart. Use `git diff --cached --name-only -z --diff-filter=d` for the new call. The filter leaves out staged deletions. Without it the guard would refuse the commit that takes a private file back out of the repo.

**Tests** (temp repos and a temp `CLAUDE_CONFIG_DIR`, never the real one):

1. No `~` folder: silent at session start, commit allowed.
2. A `~` folder, not ignored: one line at session start, and the relay line is `RELAY FIRST`, not `STAY QUIET`.
3. A `~` folder that `.gitignore` hides: still one line.
4. The same with an empty Queue: still one line. With no `NEXT.md`: silent.
5. A file staged under `~/`: refused, even after the diff was read.
6. A nested repo staged under `~/`: refused.
7. A copy of the profile staged under its own name: refused. An unrelated `profile.md` with other content: allowed.
8. The real profile's own repo: allowed.
9. A file called `a~/b.md` or `docs/~notes.md`: allowed.
10. Neither setting present and no private files on the machine: allowed, no error.
11. A file under `~/` that was committed earlier, now staged as a deletion: allowed.

**Known misses, accepted:** a copy under another name, a copy that was edited, and `git commit -a`, where nothing is staged when the guard looks.

## Stage 2: commands written for a person (if Q2 is A)

**Files:** `skills/wrap/SKILL.md` (step 3), `hooks/session_orientation.py` (`check_next()`), `tools/test_session_orientation.py`.

1. Step 3 gets one short paragraph: *a command in a brief or a watch that somebody will run uses `"$HOME/..."` in double quotes, never `~/...`. PowerShell does not expand `~` for programs such as `git`, so it makes a folder named `~` instead.* It goes in the skill, not the always-loaded rules, because briefs and watches are written at the wrap. It also leaves the size limit proposed in the B24 brief alone.
2. `check_next()` looks at `NEXT.md` and every brief it links to, from the Queue or a watch. It flags a command, in a fenced block or in backticks, that starts with `git`, `gh`, `glab`, `python`, `python3`, `py`, `claude`, `node`, `npm` or `pip` and has a word starting with `~/` or `"~/`. It prints the file and line. It is a wrap-time check, so it adds nothing to session start.
3. Do not skip a fenced block marked `bash` or `sh`. The mark does not stop a person from pasting it into PowerShell, and `"$HOME/..."` is right in bash too.
4. Other bash-only text (`rm -rf`, `$(cut ...)`) is left out on purpose. In PowerShell it fails with an error the person sees. `~` is the one that goes wrong silently.

**Tests:** `git clone <url> ~/x` in backticks is flagged; `git clone <url> "$HOME/x"` is not; a path alone, such as `~/.claude/settings.json`, is not; prose that has the word git and a `~/` path in separate backticks is not; the same command in a block marked `bash` is flagged; one in a brief that only a watch links to is flagged; today's `NEXT.md` gives no finding.

`AGENTS.md` says a changed skill gets its evals run with skill-creator. The unattended run cannot do that, so leave it to the attended pass and say so in the PR.

## Not checked

- Newer PowerShell versions may expand `~` for programs themselves. Windows PowerShell 5.1, which Windows ships with, does not. The rule is right either way.
- Neither the `"$HOME/..."` form nor the nested-repo behaviour was tried here. Stage 1's test 6 settles the second. Try the first in PowerShell before the rule is merged.
- Briefs and watches in other projects were not searched.

## Order

Stage 1 first: it covers the harm. Both stages change `session_orientation.py`, so do not run them at the same time. Two `INBOX.md` bullets (2026-12-23 and 2027-01-01) ask for other fixes in `staged_review_guard.py`. Do those before stage 1 or after it, not beside it.

## Fields line to paste into BACKLOG.md

With Q1 A or B, and Q2 A:

`Sonnet` · effort `medium` · `AFK/Auto`

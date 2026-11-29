# "do 0": review the open PRs, then sweep the merged ones

Both halves run in this one session. `<root>` is the plugin root, as in `SKILL.md`. Read the PRs
live (`gh pr list`, `gh pr view`); the orientation's list comes from a cache that can be a session
old. With no open PR, go straight to step 4.

1. **Review each open PR.**
   - Read the diff against the PR body (the dossier, for an `afk/` PR) and any `Scheduled review`
     comment. A claim the diff does not support is a finding.
   - Settle every "needs the reviewer's check" finding by running the check.
   - Note CI and `CONFLICTING`.
2. **Publish ONE Artifact page for the batch**, a card per PR: what it does (2 lines), **the calls
   made on their behalf FIRST**, your verdict, CI and the link. Offer an outside (Cursor) review in
   one line. Without an Artifact tool, give the same cards in the reply.
3. **They press Squash and merge themselves.** Never run `gh pr merge`. Wait for them. If a merge
   made another PR `CONFLICTING`, rebase that branch, re-run the tests and push with
   `--force-with-lease`.
4. **Sweep.** Pull the merges into the main checkout (`git pull --ff-only`), then run the dry run:

   ```bash
   sh "<root>/hooks/run.sh" tools/branch_sweep.py
   ```

   Add `--apply` to remove what it lists as removable. **Anything under "stays" or "remote branches"
   is deleted only on their yes**, named one by one with its last commit date. Then write the prose
   half it prints. A merged groom PR whose brief ends in open `Qn.` questions also gets a
   `## Decisions` line in `NEXT.md` naming the brief (B100); `session_orientation.py --check`
   lists any that are missing one.
5. **`/cairn:wrap`.**

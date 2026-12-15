# Review fixes, residuals and shipping (steps 7 and 9)

## The work must be committed before review

A review can leave out files that are not committed. Before step 7, commit the files this run changed, by name. Never `git add -A`: a file that was already dirty before the run stays uncommitted and is named in the reply.

## Which review findings to apply

`review` reports findings; the loop applies the eligible ones itself. Apply a finding only when **all** of these hold:

1. It comes with a concrete fix.
2. It comes with a concrete failure case (the input or state that goes wrong), and you can see it in the code.
3. The fix is mechanical: one coherent change, no change to a contract, permission or security stance, no new public interface, no behavior change that needs the user's sign-off.
4. The evidence still matches the code at the cited `file:line` before you edit.

Do not apply what needs a design conversation, what is advisory, or what changes behavior, contracts, authentication or permissions. Apply the eligible fixes in severity order, commit them (`fix(review): apply review findings`), then run the check again and review the fix diff again: the revision changed, so the earlier review and check no longer count. When nothing was applied, say so.

## Residuals

Residuals are the actionable findings not applied. They are undecided, not accepted debt: the user decides each one (fix it on this branch, dismiss it, or file it for later). Record them where the user already looks:

- **When a pull request will exist:** a section in its body, `## Review findings left for you`, one checkbox per item: `- [ ] <severity> — <file:line> — <title>`, and the suggested fix on the next line when there is one.
- **When no pull request will exist:** the same list in the reply.

Never write them to a committed file nobody will read, and never file one ticket per finding on your own. Record the review with `--revision` set to the revision it read, and with the verdict `review` gave on the final revision: Ready when nothing remains, Ready with fixes when residuals are left for the user. A Not ready verdict means findings that must be fixed before the work counts as reviewed.

## Shipping (pr mode)

Run `git remote` once. No remote means local only: commit on the branch, skip every push and pull request step, and report the branch and its head. That is a final state, not an error: never hunt for a remote.

When the project's instructions name a process for opening pull requests (a command, a stacking tool, documented steps), follow it. Otherwise:

1. Push the branch: `git push --set-upstream <remote> HEAD` (prefer `origin`). A plain push only: never `--force`, `--force-with-lease`, or a push to the default branch.
2. Open the pull request (T3 Code's pull request tools when they are available, else `gh pr create`). If one already exists for the branch, push and update its body instead.
3. The body says, in the user's language: what changed and why; how it was verified (the check command, the revision it passed on, the reviewers and the verifier by agent and model, and each acceptance criterion's result); the criteria a person still has to check by hand; the review findings left for the user; the lesson, when one was captured or is pending; and any assumption `plan` recorded. When the work has a roadmap item, the body's last line is `Roadmap: TASK-<n>`: after the merge, the T3 workflow moves that item to Entregue.
4. If CI runs on the pull request and fails, that is a check failure: read it, fix the cause, push again, and record the result with `loop.py check --result pass|fail --evidence <CI run URL> --revision <the commit CI ran on>`. It counts only when CI ran the loop's own check and that commit is the code as it is now, with nothing changed beyond it; a CI run on an earlier push is refused. Three fix rounds at most; then report what still fails.

**Merging stays with the user**, even when CI is green and even when the request asked for it: end with the pull request link and the merge as the action left for them. Deleting the branch, closing other pull requests, and anything that deletes data stay with them too.

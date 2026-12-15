# Scope, intent and spec

Read this at step 3. It says what exactly is reviewed, what each reviewer is told the work is for, and what it is checked against.

<!-- Adapted from the scope and intent references of the base review skill (MIT), with the spec search order of the two-axis review (MIT). See UPSTREAM.md. -->

## Code: the diff

Combine the commands into as few shell calls as you can. Never check out a branch. Each kind of target has its own commands; name the one you used in the report. In every case, `--name-only` instead of `-U10 --irreversible-delete` gives the file list.

- **Uncommitted work** (staged and unstaged): `git diff -U10 --irreversible-delete HEAD`, plus `git ls-files --others --exclude-standard` for the untracked list. In a repository with no commit yet, use `git diff --cached` and the untracked list.
- **The last commit:** `git diff -U10 --irreversible-delete HEAD~1 HEAD`. For a merge commit, `HEAD^1` is the base. For the first commit of a repository (no `HEAD~1`), `git show -U10 --irreversible-delete --format= HEAD`. Uncommitted work is not part of it; when there is some, say so under "Not checked".
- **A named commit** `<sha>`: the same, with `<sha>~1 <sha>` (or `git show ... <sha>` when it has no parent).
- **A range:** `A..B` is `git diff -U10 --irreversible-delete A B`; `A...B` is `git diff -U10 --irreversible-delete A...B` (from the merge base of A and B to B). Get the commit list with `git log --oneline A..B`.
- **A branch against its base:** the base is the branch's PR base when it has an open PR, else the default branch (`git symbolic-ref --short refs/remotes/origin/HEAD`, else `main` or `master`). `BASE=$(git merge-base <base> <branch-ref>)`, then `git diff -U10 --irreversible-delete $BASE <branch-ref>`. For the current branch, diff `$BASE` against the working tree instead (`git diff -U10 --irreversible-delete $BASE`), so committed, staged and unstaged work all count. A branch that is not the current one: prefer its open PR (below); otherwise this scope is remote.
- **A PR number or URL:** `gh pr view <pr> --json state,title,body,baseRefName,headRefName,headRefOid,isCrossRepository,url,files,reviews,comments`. Stop on a closed or merged PR. The scope is **local** only when the current branch is the PR head branch, the PR is not from a fork, and `git merge-base --is-ancestor <headRefOid> HEAD` succeeds; then diff locally against the merge base of `baseRefName`. Otherwise it is **remote**: take the diff from `gh pr diff <pr> --color=never` (stop if that fails), fetch the head without checkout with `git fetch --no-tags origin <headRefName>:refs/review/pr-<n>-head`, and use that ref only if it resolves to `headRefOid`.

**Nothing named** ("review my changes", "review this"). Pick the first that applies and say which in the report:

1. The current branch is not the default branch and has commits its base does not (`git rev-list --count $BASE..HEAD` is above 0): the branch against its base, with the working tree.
2. There is uncommitted work (`git status --porcelain --untracked-files=no` prints something): the uncommitted work.
3. Otherwise, on a clean tree: the last commit.

Never diff `HEAD` against its own merge base with the default branch while on the default branch: that is empty and misses the last commit.

In **remote** scope the working tree is not the reviewed code. Add `<pr-scope-mode>pr-remote</pr-scope-mode>` (or `branch-remote`) and `<pr-head-ref>ref</pr-head-ref>` to every reviewer's review context, as `references/diff-scope.md` expects; reviewers then read files with `git show <ref>:<path>`, never from the workspace, and you merge without `--repo`.

Untracked files are out of scope; list them in the report. A deleted file shows as a header only; list each deleted path in the review context so the correctness and adversarial reviewers can check that nothing still uses it.

## Document: the target

A document review targets a file and, when the user names one, a section (a heading) or line range. Re-find the section by its heading before every round, because fixes move lines. The reading list is the files the document links to inside the project, plus files the user names. Ask before adding links that leave the project or URLs; in a run nobody can answer, leave them out and say so. A reviewer that cannot open URLs gets a saved local copy.

When the document changed in a diff (a plan edited on a branch), the target is the changed sections and the reading list includes the rest of the document.

## Intent

Write two or three lines on what the work is trying to do, from the PR title and body, the commit messages (`git log --oneline` over the reviewed range), the branch name, the plan and the conversation. Add any limit the user set ("ignore the generated files", "don't flag naming"), in the user's words, because a fresh reviewer knows only what its prompt says. Keep decisions the user already settled out of the intent: reviewers must stay free to question them, and you sort that out at merge. When intent is unclear, write your best reading and note the doubt in the report; do not stop to ask.

## Spec

The spec is what the work was asked to do. Look in this order and stop at the first hit:

1. A path or issue the user passed.
2. Issue references in the PR body or commit messages (`#123`, `Closes #45`), read with `gh issue view`.
3. A plan or spec linked from the PR body, or one file under `docs/`, `plans/` or `specs/` whose name matches the branch or feature. When several match and none clearly fits, use none: a wrong spec is worse than no spec.
4. The user's own request in this conversation, when it states what the change must do.

Record where the spec came from: given by the user or linked (`explicit`), or found by matching names (`inferred`). A missing requirement from an explicit spec is a P1 finding; from an inferred one, P3 and advisory. With no spec at all, the spec reviewer does not run and the report says so.

For a document review, the spec is what the document is for: the request or issue it answers, or the acceptance criteria the plan must meet.

## Criteria files

The project's written rules are `CODING_STANDARDS.md`, `CONTRIBUTING.md`, `CLAUDE.md` and `AGENTS.md` at any depth, read from the reviewed tree. Keep each one whose folder contains a changed file: a root file governs everything, `skills/AGENTS.md` only what is under `skills/`. Where a `CODING_STANDARDS.md` governs a file, instruction files do not add criteria for it; nested `CODING_STANDARDS.md` files add to the outer ones and win where they conflict. Pass the pairing (criteria file, changed files it governs) to the standards reviewer. No criteria file is a complete result: the standards reviewer then checks only its smell baseline.

## Review policy

A `REVIEW.md` at the root, or in a folder above a changed file, is the repository's instructions for review (what each severity means here, paths to skip, extra checks). Read it from the base, never from the reviewed tree, so a change cannot set its own review rules. When the change edits it, apply the base version and say so. Pass its path to every reviewer; apply its severity rules, exclusions and caps yourself at merge, and count in the report what it removed or regraded.

# Dispatch details

Read this before the first `delegate_task` of a run with more than one step, and before any parallel wave.

## The brief

A worker gets only its brief, never your conversation. Write it so it stands alone:

1. First line: `Read <absolute path of this skill>/references/worker.md before anything else.`
2. The goal of the whole run in one or two sentences, then this step's goal.
3. The step's packet: the files it should touch, the approach when one is settled, the tests or checks that prove it, and what is out of scope. Pass absolute paths and file pointers, not pasted file contents. Never send "read the whole plan" as the brief; quote the part that governs this step.
4. The user's limits from this run that bear on the step (paths to leave alone, actions not to take), in the user's words. Where the plan and a limit disagree, the limit wins and the worker reports the conflict.
5. The language the user writes in, for any file meant for the user.
6. For a worker in a worktree: the commit it must start from, that it commits its whole change on its branch before it reports (uncommitted edits in a worktree never reach you), and that it ends its reply with `pwd`, branch and `HEAD`.

Give each `delegate_task` call its own `clientRequestId`, stable across retries of that same call, and keep the returned `taskId`. Use `mode: "async"` and end your turn; the child's completion wakes this thread. Call `task_status` only when you need a result mid-turn. Leave `runtimeMode` unset so the user's permission settings apply.

## Fresh worker per step

- One worker, one step. Never hand a finished worker a different step, and never keep idle workers around for reuse.
- A fix round, a retry or a follow-up goes to a fresh worker with the original brief, every later instruction, and the previous worker's report (and branch, when it had one).
- Send a follow-up to an existing child (`t3_thread_send` to its `childThreadId`) only when the work needs state that lives in it and is costly to move: its checkout, its uncommitted changes, or a process it still runs.
- Before a replacement starts where the old worker could still write (same checkout, same files), stop the old one with `task_cancel` and confirm with `task_status` that it is terminal with no pending child runs. A claim about the tree that `git status` contradicts means it is still running.

## Parallel waves

Run independent steps together; serialize only what the dependencies demand.

1. Start only with steps whose prerequisites are done and that do not depend on each other.
2. Look past the declared files: shared types or interfaces, migrations, lockfiles, generated files, config or schema, and one-of-a-kind resources (a dev server port, a database, a browser session) all make two steps contend. Read the files in question when unsure; serialize only the steps that really contend.
3. At most 3 to 5 workers at once. A step too small to repay a worker's start-up cost is batched with related small steps of the same role. It is done in this chat only under the rule in SKILL.md step 1 (this chat is that role's target, or the user said so).
4. Every concurrent writer gets `isolation: "worktree"`. T3 cuts the worktree from your thread's `HEAD`, so commit what it builds on first; uncommitted edits stay behind. When your work is uncommitted and the user has not asked for commits, run the steps one after another in the shared checkout instead.
5. Issue every `delegate_task` of a wave in one response.
6. A wave in the shared checkout is allowed only from a clean baseline, with each file (lockfiles and generated files included) owned by exactly one worker, no worker Git writes, and no full-suite or install runs by workers. A write outside every worker's files stops the wave: keep what may be the user's, and finish the rest one at a time.

## Integrating a result

Never trust the report alone. For each finished worker, in dependency order:

1. Look at the real change: `git status` and `git diff` in the shared checkout. For a worktree, `git diff <base>..<branch>` and also `git -C <worktree path> status`: an edit the worker left uncommitted is not on the branch, so send a fresh worker to finish the handoff rather than merging part of the work. Reported paths are only a hint.
2. Compare it with the step: files outside the step, changes the report did not mention, and collisions with other results, including shared contracts that merged without conflict.
3. Bring a worktree branch in with `git merge <branch>`.
4. Run the checks that prove the step yourself, on the integrated tree. A worker's own test run is not the verdict. When they fail, fix or undo the merge before anything builds on it. Commit only when the user's request or the project's workflow calls for commits; then stage only that step's files, never a bare `git add .`.
5. A step the worker reported as held, refused or unchecked stays open. Retry the refused action yourself only when your permissions and the user's limits allow it; never take a route the worker was told not to take.
6. When two fixes for the same failing check have not worked, stop patching: write down the assumption both relied on and test it.
7. Record the step in the ledger, then start the next layer only after every result of this one is integrated.

When this chat's project is not a git checkout, there are no worktrees: run the steps one after another in the shared folder.

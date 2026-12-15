# orchestrate: review

Reviewer: Astra (`codex/gpt-6.3-astra`, another model family than the author), through T3, 2026-12-14. Verdict: accept with fixes. Five findings:

| # | Finding | Fix |
|---|---|---|
| 1 | Small tasks could be done inline by the host, skipping the model the role names (a Codex host doing a one-line feature assigned to an unavailable Claude model) | Fixed: a step runs in the host chat only when the host is that role's target or the user said so |
| 2 | Worktree steps could lose a worker's edits: workers do not commit unless asked, but the host merged the branch, and the steps tested before integrating | Fixed: a worktree worker commits its whole change on its branch; the host checks the worktree for uncommitted edits, merges, then runs the checks; no hand-made worktrees |
| 3 | `roles.py` fell back to the sample when `--roles` named a missing file, and `check` passed a partial sheet whose missing roles inherit a disabled instance from the sample | Fixed: a missing `--roles` file is a problem; `check` also checks the sample's line for every role the sheet leaves out (tests) |
| 4 | A `family=` option was checked against T3 and sent to it as a provider option | Fixed: `family` is ours, never checked against T3 or sent (test) |
| 5 | The delegation case's `roles.md` named the disabled `claudeAgent`, so a run could stop before delegating; one grader accepted a status line as a diff review | Fixed: the case runs outside T3 with the native subagent tool; the grader needs the change's contents read before the next step; a new setup grader checks the written file parses |

Also from the same round: the family rule now matches `review` (vendor families: Opus and Fable are both Anthropic), with a test that the two tables agree. The reviewer checked the installer against this T3: it maps all six Claude roles to `claudeAgent_2`, and every resulting target runs.

## Tests with and without the skill

Run the skill-creator way on 2026-12-14, before the fixes above (one run per case and arm, Opus through subagents, a separate grader). The viewer is in the run workspace, outside the repository.

| Case | With the skill | Without |
|---|---|---|
| Stops when the role's model is missing (Portuguese) | 4/4 | 3/4 |
| Fresh worker per step, host re-checks | 2/4 | 2/4 |
| Setup detects before writing (Portuguese) | 4/4 | 3/4 |
| **All, mean per case** | **83%** | **67%** |

The fresh-worker case gave no signal: the runs were barred from delegating, and its `roles.md` named the disabled `claudeAgent`, so the run with the skill rightly stopped before dispatching (finding 5 fixes the case). What the checks missed and the runs showed: without the skill, the agent swapped models on its own (`claudeAgent` to `claudeAgent_2`, a GPT stand-in for a missing model) and wrote a free-form roles.md that `roles.py` cannot parse; with the skill, every run proposed the change and waited for the user. Cost: about 2.4 times the time (101 s against 42 s) and 21% more tokens.

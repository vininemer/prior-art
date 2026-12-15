# review: review

Reviewer: Astra (`codex/gpt-6.3-astra`, another model family than the author), through T3, 2026-12-14. Verdict: rework. Seven findings:

| # | Finding | Fix |
|---|---|---|
| 1 | A reviewer targeted at GPT that reported running as Claude still counted as another family, and a blocked preflight later accepted an unconfigured target: `Ready` with a Claude author | Fixed: a reviewer counts only when its reported model agrees with its target's family; a blocked preflight stays blocked; a target the preflight did not list is recorded as rejected (tests) |
| 2 | Malformed findings (confidence `80`) were dropped and the rounds counted as clean, giving `Ready`; a JSON `null` crashed recording | Fixed: a reviewer's whole return is validated before it counts; a bad or `null` return marks it failed, its round unclean, and it gets one fresh retry (tests) |
| 3 | Merging an actionable P1 with a matching advisory P3 produced an advisory P1 and `Ready` | Fixed: when any duplicate needs action, the merged finding needs action and keeps the highest severity (tests; end to end now `Not ready`) |
| 4 | Codex's native `spawn_agent` inherits the conversation by default, so "fresh" reviewers were not fresh; a reassignment rule contradicted orchestrate's no-substitution rule | Fixed: Codex reviewers start with `fork_turns: "none"`, Claude Code's `Agent` never forks; a reviewer that cannot start fresh is not run; no automatic reassignment, orchestrate's stop-and-ask instead |
| 5 | Document resolutions could vanish when the merge ran twice (an escalation became `None`) | Fixed: a second merge of the same round changes nothing; document rounds go straight to the verdict (test) |
| 6 | The default scope missed the last commit on a clean default branch (empty diff against the merge base) | Fixed: separate commands for uncommitted work, the last commit, a named commit, ranges, a branch against its base and a PR; never `HEAD` against its own merge base on the default branch |
| 7 | CREDITS.md lacked the review sources | Fixed: Compound Engineering, egm (Apache-2.0, notices kept), ponytail and Matt Pocock's skills rows |
| 8 | From the test run: a record path over 260 characters crashed on Windows and the reviewer silently dropped out of the merge | Fixed: short record file names (name prefix plus hash); a reviewer whose return did not save shows as failed in the merge and the verdict; output forced to UTF-8 (tests) |

Also fixed after the loop test run showed it: with no `reviewers` line in the user's roles.md (or no roles.md), review now uses the line in orchestrate's sample, the same rule orchestrate follows, instead of reporting the role missing (test).

Evals added after this round: the plan-review case now checks the edited plan itself and that a settled decision is escalated or contested, not applied; a new case reaches two clean rounds after finding a written standards violation.

## Tests with and without the skill

Run the skill-creator way on 2026-12-14, before the fixes above (one run per case and arm, Opus through subagents, a separate grader; no run could reach a reviewer from another model family). The viewer is in the run workspace, outside the repository.

| Case | With the skill | Without |
|---|---|---|
| GPT-authored retry change | 5/5 | 1/5 |
| Plan review with fresh readers | 6/6 | 2/6 |
| Shipping-cost review with no other family (Portuguese) | 6/6 | 0/6 |
| **All** | **17/17** | **3/17** |

The bare agent found every planted bug in every case; it lost on how the review was run and reported: no line numbers, nothing about model families, no fresh reviewers, no BLOCKED verdict, no round count. The two cases that expect BLOCKED got it with the skill, with the reason and how to unblock. Cost: about 4.9 times the time (261 s against 53 s) and 2.1 times the tokens. One run hit Windows' 260-character path limit in `review.py record`, and the merge then went on without that reviewer and nothing flagged it (fix 7 below).

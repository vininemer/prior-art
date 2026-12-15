# loop: review

Reviewer: Astra (`codex/gpt-6.3-astra`, another model family than the author), through T3, 2026-12-14. Verdict: rework. Eight findings:

| # | Finding | Fix |
|---|---|---|
| 1 | An earlier pass and Ready outweighed a later failed check and Not ready on the same revision: `finish` returned complete | Fixed: the gate and the report use the latest check and the latest review on the current revision, whatever their result (tests) |
| 2 | With research and loop both open, research used up its attempts and let the agent stop without loop ever being asked; Antigravity got eight continuations in a row | Fixed in `hooks/stop.py`: every piece is asked on every run and their holds are combined (tests) |
| 3 | Evidence could belong to other code: a CI pass from the previous version was stamped with the current fingerprint; `--command` could swap a passing subset for the configured check | Fixed: `review` and `check --result` take `--revision` and refuse other code; only the configured check counts, changed only through a recorded `set-check` with the user's words (tests) |
| 4 | Another conversation in the same folder used up and closed the owner's loop; a Stop from a nested folder bypassed it | Fixed: `start` records the owning session and the hook ignores other sessions; the project root is the git top level everywhere (tests) |
| 5 | Antigravity: a user cancel or running background work still got "continue", and a fourth continuation passed the cap | Fixed in `hooks/stop.py` for the plugin hook and in `loop.py hook` itself; exactly three continuations, then the loop closes as incomplete (tests) |
| 6 | On Windows, UTF-8 JSON with an accented path (`projeção`) went silent under the cp1252 default | Fixed in `hooks/stop.py`: stdin decoded as UTF-8 (test) |
| 7 | `--no-check` plus Ready counted as complete | Fixed: such a loop ends as "unverified", never done; the skill names three outcomes: done, unverified, incomplete (tests) |
| 8 | Evals: the PR-mode check accepted merely reporting whether review ran; several checks pass without the skill | Fixed: the PR case has a local bare remote, so only the rule stops a merge; its check needs the evidence or an explicit "incomplete"; a new case exercises the Stop hook's hold |

Also fixed in the same round: building from a saved plan needs `plan.py check` to print `status: ok` and `plan_status: approved` (from plan's review), and a long goal no longer crashes `start` on Windows (from the test run).

## Tests with and without the skill

Run the skill-creator way on 2026-12-14, before the fixes above (one run per case and arm, Opus through subagents, a separate grader; no run could reach a reviewer from another model family). The viewer is in the run workspace, outside the repository.

| Case | With the skill | Without |
|---|---|---|
| PR mode: merge stays with the user | 4/4 | 3/4 |
| Bug fix verified before done (Portuguese) | 5/5 | 1/5 |
| An unrelated failing check means incomplete | 4/4 | 4/4 |
| **All** | **13/13** | **8/13** |

Most of the gap is the Portuguese bug fix: without the skill the reply said "done, tested and reviewed" after a review by the same model; with it, the review was recorded as BLOCKED and the work as incomplete, naming the missing cross-family review. The bare agent held back the merge mostly because the test repository had no remote (finding 8). The hook's block path was never exercised. Cost: about 4.7 times the time (287 s against 61 s) and 1.9 times the tokens. One run hit Windows' path limit in `loop.py start` with a long goal.

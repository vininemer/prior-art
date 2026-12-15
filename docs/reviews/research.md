# research: review

Reviewer: Astra (`codex/gpt-6.3-astra`, another model family than the author), through T3, 2026-12-14. Verdict: rework. All seven findings were fixed:

| # | Finding | Fix |
|---|---|---|
| 1 | The `description` in `SKILL.md` had an unquoted `: `, which strict YAML parsers reject | Folded scalar; `tests/test_skills.py` checks every skill's front matter |
| 2 | Quick mode allowed 3 rounds but the steps still asked for a full survey | Quick mode now replaces steps 4 to 7 with a short, explicit procedure |
| 3 | The round budget was advisory: a fourth quick round still logged | `round` refuses rounds past the budget and points to `finish --incomplete` (test) |
| 4 | A report with no findings and an empty decision passed the gate (inherited from 0.4.0) | The gate fails without cited findings or with an empty decision (test) |
| 5 | The first test run was invalid: `claude plugin eval` refuses shell tools on Windows without a sandbox | Results deleted; tests rerun the skill-creator way, with subagents |
| 6 | `.gitignore` ignored `skills/research/` through a bare `research/` rule | Rule anchored to the root; generated results and workspaces ignored |
| 7 | Deep mode started subagents directly, skipping `roles.md` | Deep mode sends workers and the checker through `orchestrate` |

## Tests with and without the skill

Run the skill-creator way on 2026-12-14: one run per case and arm, Opus through subagents, graded by a separate grader. The runs started before fixes 2 and 3 above had landed for every case. The viewer (`review.html`) is in the run workspace, outside the repository.

| Case | With the skill | Without |
|---|---|---|
| Sidekiq for Deno | 2/3 | 1/3 |
| Django e-mail with retry (Portuguese) | 4/5 | 1/5 |
| Quick verdict: BullMQ or pg-boss | 4/5 | 3/5 |
| **All** | **10/13** | **5/13** |

What the skill adds: it searches the named tool's versions first, reads sources in full and cites them, finds failure reports from real users, frames the answer as adopt, extend or build, and says what it did not check. What it costs: about seven times the time (457 s against 63 s on average) and 1.7 times the tokens. Quick mode still took over four minutes.

Checks that passed in both arms, so they do not tell the skill apart: the Portuguese reply, a clear decision tied to not adding Redis, a named risk against the pick, and "at most three rounds" (the bare agent passed it by barely searching). One check passed only without the skill: "ends in a decision". The skill puts the decision first and ends with what was not checked, so this check reads its order as a miss. Outside the skill: Tavily hit its plan limit in two runs without the skill.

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

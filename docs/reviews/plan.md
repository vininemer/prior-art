# plan: review

Reviewer: Astra (`codex/gpt-6.3-astra`, another model family than the author), through T3, 2026-12-14. Verdict: accept with fixes. Six findings:

| # | Finding | Fix |
|---|---|---|
| 1 | Approval was recorded but nothing downstream enforced it: `plan.py check` prints `status: ok` with `plan_status: needs-input`, and neither orchestrate nor loop read `plan_status` | One rule, in SKILL.md "What counts as approved": a saved plan needs `status: ok` and `plan_status: approved` from `check`; a chat-only plan needs the user's explicit yes, said aloud before building. orchestrate checks it; loop: with its own fixes |
| 2 | Rounds of four questions exceed what the hosts' question tools take (Codex three questions, every host at least two options), so the mandatory playback cannot always use them | Fixed: at most four, or the host's limit; 2 to 4 real options, recommended first; the playback is a question-tool call with free-text corrections |
| 3 | The gate forbade handing work to orchestrate before approval, yet research and the plan's cross-model review go through orchestrate | Fixed: read-only work for the plan (research, lookups, the plan's review) may go through orchestrate before approval; building may not |
| 4 | Valid Portuguese plans failed the checker: "TODO pedido" and "QUANDO o valor for < 10" read as placeholders; an indented `- Verificação:` under a criterion lost its link | Fixed: placeholders only in their placeholder forms; nested check lines stay with their criterion (Portuguese regression tests) |
| 5 | Evals could penalize compliance (playback waits for confirmation while a case expects a finished plan in one run) and one grader accepted a single question without covering the open decisions | Fixed: the JSON case confirms up front; new graders for the time zone, stopping at approval and the first round's open decisions; the report check must name what proves old months still work |
| 6 | CREDITS.md lacked the plan sources | Fixed: Compound Engineering, Matt Pocock's skills, Superpowers and zeroshot rows |
| 7 | From the test run: `plan.py path` crashed past Windows' 260-character path limit | Fixed: the topic part is capped and the path kept under 240 characters, with a clear message otherwise (tests) |

## Tests with and without the skill

Run the skill-creator way on 2026-12-14, before the fixes above (one run per case and arm, Opus through subagents, a separate grader). The viewer is in the run workspace, outside the repository.

| Case | With the skill | Without |
|---|---|---|
| JSON output, settled decisions | 6/6 | 5/6 |
| WhatsApp reminder, asks after reading (Portuguese) | 6/6 | 6/6 |
| Monthly report, cause in the code (Portuguese) | 6/6 | 4/6 |
| **All** | **18/18** | **15/18** |

The skill made the difference on three checks, mostly layout: the plain opening kept apart from file and code names, and a check for "what must keep working". The bare agent also read the code before asking, asked one round with the recommended option first and built nothing. Both arms ran with the author's own always-on rules loaded (`clear-plans`, `ask-questions`), which ask for the same plain opening, map and recommended option first; that helped the bare agent. Cost: about 2.3 times the time (171 s against 74 s) and 1.6 times the tokens. One run hit Windows' 260-character path limit in `plan.py path`.

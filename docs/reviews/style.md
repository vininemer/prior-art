# style: review

Reviewer: Astra (`codex/gpt-6.3-astra`, another model family than the author), through T3, 2026-12-14. Verdict: accept with fixes. Six findings:

| # | Finding | Fix |
|---|---|---|
| 1 | `facts.py` missed changed values: `-12,5%` to `12,5%`, `03/04/2026` to `04/03/2026`, `6h40 para 2h15` to `6h15 para 2h40` (signs dropped, compound values split, counts ignored) | Fixed: signed numbers, dates, times and ranges stay whole tokens, and counts are compared; regression tests for the three cases and for a value kept once of two |
| 2 | Editing a file in place could overwrite the original before the fact check compared against it | Fixed: keep the original in a temp file (or `git show HEAD:<file>`), write the candidate, run the check, only then replace the file |
| 3 | Some Portuguese substitutions changed meaning ("atua como intermediária", an ongoing "estaremos analisando", "tratar" versus "resolver") | Fixed: each substitution only where the meaning is the same, with the cases where the original is right ("atua como intermediária", an ongoing "estaremos analisando", "tratar de" versus "resolver") |
| 4 | Mode was chosen by grammatical form instead of intent ("Pode reescrever...?" picked detect) | Fixed: the mode follows what the user asks for; unclear intent defaults to detect, which changes nothing |
| 5 | The always-on "skipped / risk" ending clashed with artifact-only edits and other pieces' own reply formats | Fixed: a format the user or another piece asks for wins; a file asked for with no commentary gets no ending unless something was skipped or is at risk |
| 6 | Two graders could pass incomplete work (inclusive date boundary; a dropped "dentro do orçamento aprovado") | Fixed: the since case needs 1390.50 for `--since 2026-10-02` and rejects extra helpers; the e-mail case rejects a problem with no quote or fix; a new grader checks every claim keeps its meaning |

## Tests with and without the skill

Run the skill-creator way on 2026-12-14, before the fixes above (one run per case and arm, Opus through subagents, a separate grader). The viewer is in the run workspace, outside the repository.

| Case | With the skill | Without |
|---|---|---|
| Point out, do not rewrite, an e-mail (Portuguese) | 7/7 | 3/7 |
| Report without AI voice (Portuguese) | 7/7 | 6/7 |
| Smallest change: a `--since` filter | 6/6 | 5/6 |
| **All** | **20/20** | **14/20** |

Eleven of the twenty checks passed in both arms. What told them apart: in the e-mail case, the bare agent gave fixes for only some findings and treated a quoted contract clause as something to change; in the report case, only the skill compared the original and the rewrite with `facts.py`; in the code case, only the skill named what it skipped. The graders flagged two weak checks, both tightened in fix 6. Cost: about 6 seconds and 9,000 tokens more per run.

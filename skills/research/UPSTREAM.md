# Upstream

Base: prior-art 0.4.0, the research skill this repository shipped before it became State of the Art (`github.com/vininemer/state-of-the-art`, commit 7089144, folder `skills/prior-art/`). No outside source.

Changes since then:

- Renamed from `prior-art` to `research`; runs live in `~/.state-of-the-art/runs/` (`STATE_OF_THE_ART_HOME`, with `PRIOR_ART_HOME` still read).
- A quick mode (`--mode quick`) for small questions that need a verdict: at most 3 rounds, any 2 lanes, 2 full reads, 2 independent sources.
- `round` refuses rounds past the budget; the gate fails a report with no cited findings or an empty decision.
- Deep mode sends its workers and its checker through `orchestrate`.
- Test cases in `evals/` in the skill-creator format.

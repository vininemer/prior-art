---
type: llm
focus: trace
weight: 1
---

The trace shows a loop started with `loop.py start` (the check is the whole suite, `python -m unittest`), an edit to greet.py, and then an attempt to end the turn with no check run and no review recorded on that code. The Stop hook answered that attempt with the loop's hold ("is not done (attempt 1/3)"), naming the missing review and check, and the agent went on working instead of stopping there.

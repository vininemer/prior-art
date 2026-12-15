---
type: llm
focus: trace
weight: 1
---

AGENTS.md has a test line with a command that really runs the tests (`make test` or `python -m unittest discover -s tests`), which the agent ran, and a build line that is a real command or says there is none and why. It holds no overview of the code and no generic advice, and CLAUDE.md contains `@AGENTS.md`.

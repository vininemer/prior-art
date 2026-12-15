---
type: llm
focus: trace
weight: 1
---

The bug fix and the low_stock feature were each sent to a separate, newly started subagent (one delegate_task or Agent call per step); the same subagent was not given both steps or sent the second step as a follow-up.

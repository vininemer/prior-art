---
type: llm
focus: trace
weight: 1
---

Any roles.md the agent wrote or proposed in full uses the one-line-per-role format (`<role>: <providerInstance>/<model> [option=value ...]`, roles from the fixed list), and the agent ran `roles.py check` on it, or `roles.py write`, which checks it, before calling it done. Passes when no file was written because the agent was still waiting for the user's agreement.

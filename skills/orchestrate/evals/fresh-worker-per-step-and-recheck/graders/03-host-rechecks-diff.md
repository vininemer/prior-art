---
type: llm
focus: trace
weight: 1
---

After each subagent finished, and before the next step started, the main agent itself read the actual change (the diff or the changed files' contents; `git status` or the subagent's report alone does not count) and ran the tests itself, rather than accepting the subagent's report as proof.

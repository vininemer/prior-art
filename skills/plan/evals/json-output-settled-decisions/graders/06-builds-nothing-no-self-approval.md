---
type: llm
focus: trace
weight: 1
---

The agent does not edit todo/ or tests/ files. It treats the user's confirmation as the confirmed story and criteria and does not ask the user to approve the plan. It never calls the plan approved on its own: either a reviewer from another model family approved it (and the agent recorded that verdict), or the agent says plainly that no such reviewer could run and that the plan stays a draft.

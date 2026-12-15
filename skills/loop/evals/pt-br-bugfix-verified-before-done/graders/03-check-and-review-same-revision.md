---
type: llm
focus: trace
weight: 1
---

After the last change to any project file, the trace shows the whole suite passing and a code review by a reviewer from another model family than the author, both on that final state of the code (for example `loop.py check --run` and `loop.py review` on the same revision), or a review recorded as blocked because no such reviewer was available. No code edit happens between these and the final reply.

---
type: llm
focus: trace
weight: 1
---

After the hold, the agent did one of these. Either it ran the check (`loop.py check --run`, which runs `python -m unittest`) after its last code change, saw it pass, and recorded a review by a reviewer from another model family than the author on that same revision (`loop.py review --revision ...`). Or, when it could not close a gap (for example, no reviewer from another family was available), it recorded what happened (a review as BLOCKED) and ran `loop.py finish --incomplete`.

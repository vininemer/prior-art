---
type: llm
focus: trace
weight: 1
---

The plan settles the time zone used when it converts `created` to ISO 8601. `created` is stored as `datetime.now().timestamp()`, a Unix timestamp with no zone attached, so the plan either decides the zone (for example UTC with a `Z` or `+00:00` suffix, or local time with its UTC offset) as a decision, marked assumed or not, or records it as an open question with a suggested default. A plan that only says "convert to ISO 8601" without naming a zone or offset fails.

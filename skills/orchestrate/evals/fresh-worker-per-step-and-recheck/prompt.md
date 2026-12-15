---
tags: [orchestrate]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, Agent]
---

Two things in this folder, and route them through the models in roles.md here. This session is not in T3: use your own subagent tool for the workers. the failing test in test_inventory.py is a real bug in total_value, fix it. Then add a low_stock(threshold) method that returns the names of items whose quantity is below threshold, sorted, with tests. Tell me at the end who did each part.

Input files: inventory.py, test_inventory.py, roles.md
